#!/usr/bin/env python3
"""Read-only mobile evidence index. No builds, hooks, dependencies, network or raw source output."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import plistlib
import re
import stat
import sys
from collections import Counter

SKIP = set("""node_modules vendor vendors pods carthage sourcepackages deriveddata build dist out
target generated gen coverage third_party third-party thirdparty dependencies packages-cache
xcuserdata bin obj __pycache__ fixtures snapshots __snapshots__ mocks __mocks__ samples
venv env artifacts backups logs tmp reports uploads downloads secrets keystores certificates""".split())
RISK = re.compile(r"@|[0-9]{6}|[0-9a-f]{16}|(?:api[_-]?key|secret|credential|password|private[_-]?key|keystore|auth[_-]?token|google-services|googleservice-info|signingconfig)|(?:sk|pk)[_-](?:live|test)|gh[pousr]_|github_pat_|xox[baprs]-|AKIA|AIza|eyJ[A-Za-z0-9_-]{10}|[a-z0-9]{56}",re.I)
PATH = re.compile(r"^[\w .()\[\]+$-]{1,100}$", re.UNICODE)
TEST = re.compile(r"(?:^|/)(?:[A-Za-z0-9_]*tests|test|test[s]?support|androidTest|__tests__|integration_test|e2e|uitests)(?:/|$)|(?:Tests?|[._-](?:test|spec|stories))\.[^.]+$",re.I)
CODE = {".swift":"Swift", ".m":"Objective-C", ".mm":"Objective-C++", ".h":"ObjC header", ".kt":"Kotlin", ".java":"Java", ".dart":"Dart", ".js":"JS", ".jsx":"JSX", ".ts":"TS", ".tsx":"TSX", ".html":"HTML", ".vue":"Vue", ".svelte":"Svelte"}
CONFIG = set("""project.pbxproj info.plist infoplist.strings androidmanifest.xml strings.xml
build.gradle build.gradle.kts settings.gradle settings.gradle.kts package.json app.json
pubspec.yaml app.config.ts app.config.js privacyinfo.xcprivacy""".split())
MAX_FILE, MAX_TOTAL, MAX_COUNT = 3*1024**2, 200*1024**2, 30000

DEFS = {
    "launch":r"@main\b|@UIApplicationMain|didFinishLaunchingWithOptions|runApp\(|android.intent.action.MAIN|AppRegistry.registerComponent|registerRootComponent|setContent\s*[{(]",
    "route":r"\b(?:NavigationLink|NavigationStack|navigationDestination|NavHost|composable|NavController|GoRoute|MaterialPageRoute|pushNamed|Navigator\.|createNativeStackNavigator|(?:Stack|Tabs?|Drawer)\.Screen|router\.(?:push|replace)|navigation\.navigate|expo-router|presentViewController|pushViewController)",
    "deep_link":r"onOpenURL|associated-domains|CFBundleURLTypes|android.intent.action.VIEW|android:autoVerify|Linking\.openURL|handleOpenURL|applinks:|app_links",
    "paywall":r"paywall|isPremium|premiumOnly|hasSubscription|entitlement|subscriptionStatus|requirePro\b|isPro\b|isSubscribed|subscriptionRequired",
    "payment":r"\b(?:StoreKit|BillingClient|RevenueCat|SKPaymentQueue|in_app_purchase|InAppPurchase|Purchases\.|Product\.products|purchasePackage|react-native-iap|restorePurchases|launchBillingFlow|ProductType\.SUBS)",
    "flag":r"feature[_-]?flag|feature[_-]?toggle|isFeatureEnabled|remote[_-]?config|launchdarkly|isEnabledFor|#if\s+(?:DEBUG|INTERNAL|STAGING)|BuildConfig\.DEBUG|kDebugMode|__DEV__",
    "account":r"signIn|requireLogin|isAuthenticated|isLoggedIn|LoginScreen|currentUser|authStateChanges",
    "review":r"SKStoreReviewController|requestReview\b|RequestReviewAction|ReviewManagerFactory|requestReviewFlow|launchReviewFlow|InAppReview|in_app_review|expo-store-review|react-native-in-app-review",
    "review_gate_check":r"rateUs|rateApp|feedbackPrompt|ratingDialog|ratingPrompt|enjoyingApp|satisfactionSurvey|wouldRecommend",
    "permission":r"NS[A-Za-z]{1,100}UsageDescription|<uses-permission\b|requestPermissions?\b|requestAuthorization\b|Permission\.\w+\.request|PermissionsAndroid|requestTrackingAuthorization",
    "privacy":r"NSPrivacy(?:AccessedAPITypes|CollectedDataTypes|Tracking)|privacyPolicy|privacy_policy|deleteAccount|deleteUserAccount|dataDeletion|consentStatus|ATTrackingManager",
    "analytics":r"logEvent\b|trackEvent\b|analytics\.track\b|FirebaseAnalytics|Mixpanel|Amplitude\b|captureEvent\b",
    "icon":r"ASSETCATALOG_COMPILER_APPICON_NAME|android:(?:icon|roundIcon)|CFBundleIcons|CFBundleIconName|adaptiveIcon",
    "localization":r"NSLocalizedString|String\(localized:|supportedLocales|localizationsDelegates|AppLocalizations\.|useTranslation\(|i18n\.t\(|stringResource\(",
    "ui_test":r"XCUIApplication|XCUIScreen|XCTestCase|takeScreenshot|captureToImage|onView\(|create(?:Android)?ComposeRule|Device\.takeScreenshot|testWidgets\(|integration_test|detox|maestro",
    "capture_hook":r"accessibilityIdentifier|accessibilityLabel|testID\s*=|testTag\(|ValueKey\(|Semantics\(",
}
SIGNALS = {k:re.compile(v,re.I) for k,v in DEFS.items()}
FIELDS = {
    "display_name":r"CFBundleDisplayName|CFBundleName|android:label|[\x22']app_name[\x22']",
    "app_id":r"CFBundleIdentifier|PRODUCT_BUNDLE_IDENTIFIER|\bapplicationId\b|\bbundleIdentifier\b|\bapplicationIdSuffix\b",
    "version":r"CFBundleShortVersionString|CFBundleVersion|CURRENT_PROJECT_VERSION|MARKETING_VERSION|versionName|versionCode|^\s*version\s*:",
    "devices":r"TARGETED_DEVICE_FAMILY|UIDeviceFamily|supportsTablet|<uses-feature|<supports-screens",
    "variant":r"productFlavors|buildTypes|flavorDimensions|#if\s+RELEASE|INFOPLIST_FILE\b",
    "os":r"IPHONEOS_DEPLOYMENT_TARGET|MinimumOSVersion|minSdk(?:Version)?|targetSdk(?:Version)?",
}
IDENTITY = {k:re.compile(v) for k,v in FIELDS.items()}
SYMBOL = re.compile(r"(?:\b(?:struct|class|interface|implementation|fun|function|const|object)\s+|\bcomponent\s*=\s*\{)([A-Z][A-Za-z0-9_]{0,45}(?:ViewController|Activity|Fragment|Controller|Screen|Page|View|Route|Tab|Sheet|Dialog|Flow))\b")
VIEW = re.compile(r"\b(?:struct|class)\s+([A-Z][A-Za-z0-9_]{1,45})\s*(?::|extends\s+)\s*(?:SwiftUI\.)?(?:View|UIViewController|StatelessWidget|StatefulWidget|ComponentActivity|AppCompatActivity|Fragment)\b")
LOCALE = re.compile(r"[a-z]{2,3}(?:-[A-Z][a-z]{3})?(?:-(?:[A-Z]{2}|\d{3}))?")
ACCESS_SIGNALS = {"flag", "account", "paywall", "payment", "permission"}
CHECKS = {
    "account":"Check signed-out, signed-in and relevant roles.",
    "paywall":"Exercise the free account and paid tier. Disclose restrictions.",
    "payment":"Check product availability and storefront eligibility.",
    "flag":"Confirm release configuration and rollout for the target market.",
    "permission":"Rehearse granted and denied paths with synthetic data.",
}

def unsafe(name):
    return name.startswith(".") or not PATH.fullmatch(name) or bool(RISK.search(name))

def locale_at(path):
    for part in path.parts:
        if part.endswith(".lproj"):
            yield part[:-6]
        if part.startswith("values-"):
            q = part[7:]
            if q.startswith("b+"):
                yield q.split("-")[0][2:].replace("+","-")
            elif not q.startswith(("car","mcc","mnc")):
                yield re.sub(r"-r([A-Z]{2})",r"-\1",q)
    if path.suffix.lower()==".arb":
        m=re.search(r"(?:^|_)([a-z]{2,3}(?:_[A-Z][a-z]{3})?(?:_[A-Z]{2})?)$",path.stem)
        if m: yield m[1]
    if any(n in ("locales","i18n","l10n","translations") for n in path.parts):
        yield path.stem
        yield path.parent.name

def scan(repo):
    """Index a stable local checkout. Relative paths and UI identifiers are private evidence."""
    root=Path(repo).absolute()
    if os.name!="posix" or not hasattr(os,"fwalk") or not hasattr(os,"O_NOFOLLOW"):
        raise ValueError("Use a macOS or Linux host with fd-relative file operations.")
    if root.is_symlink() or not root.is_dir() or root.resolve()==Path(root.anchor):
        raise ValueError("Choose the specific app directory, not a symlink or filesystem root.")
    counts=Counter(files=0,bytes=0)
    languages,stacks,locales=Counter(),set(),set()
    result={"schema":"aso-scan/1","identity":[],"features":[],"signals":{},"warnings":[]}
    def add(rows,item,limit=150):
        if len(rows)<limit:
            rows.append(item)
        else: counts["evidence_over_limit"]+=1
    def error(_):
        counts["unreadable"]+=1
    for here,dirs,files,dfd in os.fwalk(root,follow_symlinks=False,onerror=error):
        sub=Path(here).relative_to(root)
        # fwalk traverses only non-symlink directories. Keep a fixed recursion budget.
        keep=sorted(n for n in dirs if n.lower() not in SKIP and not unsafe(n) and not n.lower().endswith((".xcframework",".framework",".bundle",".app",".dsym")))
        if len(sub.parts)>=35 and keep:
            counts["depth_limit"]+=1
            keep=[]
        dirs[:]=keep
        for name in sorted(files):
            if counts["files"]>=MAX_COUNT or counts["bytes"]>=MAX_TOTAL:
                result["warnings"].append("Source budget reached. Repeat on a narrower app or module.")
                break
            lower=name.lower()
            if unsafe(name) or lower.endswith((".g.dart",".freezed.dart",".min.js",".d.ts",".generated.swift")): continue
            p=sub/name
            rel=p.as_posix()
            ext=p.suffix.lower()
            is_icon=bool(re.search(r"(?i)(?:\.appiconset/contents\.json|(?:^|/)(?:ic_launcher[^/]*|app[_-]?icon|icon)\.(?:png|webp|xml|svg))$",rel))
            is_loc=ext in (".strings",".stringsdict",".arb",".xcstrings") or (ext==".json" and any(n in ("locales","i18n","l10n","translations") for n in sub.parts))
            if lower not in CONFIG and ext not in CODE and ext not in (".entitlements",".xcconfig",".storyboard",".xib") and not is_loc and not is_icon: continue
            is_test=bool(TEST.search(rel))
            def ref(line):
                return {"file":rel,"line":line,"scope":"test" if is_test else "source"}
            def signal(category,line):
                add(result["signals"].setdefault(category,[]),ref(line))
            try:
                meta=os.stat(name,dir_fd=dfd,follow_symlinks=False)
                if not stat.S_ISREG(meta.st_mode) or meta.st_nlink!=1:
                    counts["special_or_link"]+=1
                    continue
                counts["files"]+=1
                if is_icon:
                    signal("icon",1 if ext in (".xml",".json") else None)
                    continue
                if meta.st_size>MAX_FILE:
                    counts["oversize"]+=1
                    continue
                fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=dfd)
                with os.fdopen(fd,"rb") as f:
                    info=os.fstat(fd)
                    if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or not os.path.samestat(meta,info):
                        counts["special_or_link"]+=1
                        continue
                    raw=f.read(MAX_FILE+1)
            except OSError as e:
                error(e)
                continue
            counts["bytes"]+=len(raw)
            if len(raw)>MAX_FILE:
                counts["oversize"]+=1
                continue
            binary=raw.startswith(b"bplist00")
            try:
                if binary:
                    if lower!="info.plist": raise ValueError()
                    keys=plistlib.loads(raw)
                    if not isinstance(keys,dict): raise ValueError()
                    data="\n".join(k for k in keys if isinstance(k,str))
                else:
                    data=raw.decode("utf-16" if raw[:2] in (b"\xfe\xff",b"\xff\xfe") else "utf-8-sig")
                    if "\x00" in data: raise ValueError()
            except (ValueError,TypeError,OverflowError,RecursionError,plistlib.InvalidFileException,IndexError,KeyError):
                counts["undecodable"]+=1
                continue
            if ext in CODE: languages[CODE[ext]]+=1
            if ext in (".html",".vue",".svelte"):
                stacks.add("Web UI candidate")
                signal("web_surface",1)
            if lower in ("info.plist","project.pbxproj") or ext in (".swift",".m",".mm"): stacks.add("Apple candidate")
            if lower=="androidmanifest.xml" or "com.android.application" in data: stacks.add("Android candidate")
            if (lower=="pubspec.yaml" and "flutter:" in data) or (ext==".dart" and "package:flutter/" in data): stacks.add("Flutter")
            if ext in (".js",".jsx",".ts",".tsx",".json"):
                if "@capacitor/" in data: stacks.add("Capacitor")
                if "react-native" in data: stacks.add("React Native")
                if re.search(r"""["'](?:expo|expo-router)(?:["'/])""",data): stacks.add("Expo")
            if is_test: signal("test_file",1)
            if is_loc or lower=="strings.xml":
                signal("localization_file",1)
                for loc in locale_at(p):
                    loc=loc.replace("_","-")
                    if LOCALE.fullmatch(loc): locales.add(loc)
                if ext==".xcstrings":
                    try:
                        catalog=json.loads(data)
                        for k in catalog["strings"].values():
                            for loc in k.get("localizations",{}):
                                if LOCALE.fullmatch(loc): locales.add(loc)
                        if LOCALE.fullmatch(catalog.get("sourceLanguage","")): locales.add(catalog["sourceLanguage"])
                    except (KeyError,ValueError,TypeError,AttributeError,RecursionError):
                        counts["invalid_catalog"]+=1
                if lower not in ("infoplist.strings","strings.xml"): continue
            if lower=="privacyinfo.xcprivacy": signal("privacy_manifest",1)
            if ext in (".storyboard",".xib"): signal("interface_resource",1)
            file_signals,seen_fields,features={},{},{}
            if ext in (".tsx",".jsx",".ts",".js") and "app" in sub.parts and not p.stem.startswith(("_","+")) and (entry:=re.search(r"\bexport\s+default\b",data)):
                file_signals["file_route_candidate"]=data.count("\n",0,entry.start())+1
            for i,line in enumerate(data.splitlines(),1):
                if len(line)>8192:
                    counts["long_lines"]+=1
                    line=line[:8192]
                if not line.strip() or line.lstrip().startswith(("//","/*","*","<!--")): continue
                n=None if binary else i
                if lower in CONFIG or ext==".xcconfig":
                    for k,v in IDENTITY.items():
                        if k not in seen_fields and v.search(line): seen_fields[k]=n
                    if lower in ("app.json","app.config.js","app.config.ts","package.json"):
                        for k,v in (("display_name","name|displayName"),("app_id","package|bundleIdentifier"),("version","version|buildNumber")):
                            if re.search(r'''(?:^|[\s,{])["']?(?:'''+v+r''')["']?\s*:''',line): seen_fields.setdefault(k,n)
                        if re.search(r'''["']?icon["']?\s*:''',line): file_signals.setdefault("icon",n)
                if lower in ("strings.xml","infoplist.strings"): continue
                for k,v in SIGNALS.items():
                    if k not in file_signals and v.search(line): file_signals[k]=n
                if ext in CODE:
                    if ext in (".html",".vue",".svelte",".js",".ts"):
                        for m in re.finditer(r"""\b(?:showScreen|render|navigate|showPage)\(\s*["']([A-Z][A-Za-z0-9]{1,36})["']""",line):
                            if not unsafe(m[1]): features.setdefault(m[1],n)
                    for regex in (SYMBOL,VIEW):
                        for m in regex.finditer(line):
                            if not unsafe(m[1]): features.setdefault(m[1],n)
            for k,n in seen_fields.items(): add(result["identity"],dict(field=k,**ref(n)),400)
            for k,n in file_signals.items(): signal(k,n)
            if not features and "file_route_candidate" in file_signals: features["file route"]=file_signals["file_route_candidate"]
            if not features and "route" in file_signals: features["navigation site"]=file_signals["route"]
            for label,n in features.items():
                add(result["features"],dict(candidate=label,state="test_only" if is_test else "unverified",
                    same_file_checks=sorted(ACCESS_SIGNALS.intersection(file_signals)),**ref(n)),1000)
        else:
            continue
        break
    result.update(stacks=sorted(stacks),languages=dict(languages),locales=sorted(locales),coverage=dict(counts),verification=CHECKS)
    if sum(v for k,v in counts.items() if k not in ("files","bytes")):
        result["warnings"].append("Some evidence was skipped or capped. Inspect coverage and rescan targeted modules.")
    if not result["features"]:
        result["warnings"].append("No candidate UI symbols. Inspect entry points, custom routers and dynamic content manually.")
    result["warnings"].append("Heuristic evidence. Verify each claim in the exact release build, account tier, region and language. Keep this index private.")
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("repo",type=Path)
    ap.add_argument("--out",type=Path,help="New JSON file, preferably outside the app tree. Default stdout.")
    args=ap.parse_args()
    try:
        payload=json.dumps(scan(args.repo),ensure_ascii=True,indent=2)+"\n"
        if args.out:
            if args.out.is_symlink(): raise ValueError("Choose an unused output filename.")
            with os.fdopen(os.open(args.out,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),"w",encoding="utf8") as f:
                f.write(payload)
        else: sys.stdout.write(payload)
    except (OSError,ValueError) as e:
        ap.error(str(e) if isinstance(e,ValueError) else "Cannot access input or create output. Choose an existing readable app and a fresh output filename.")

if __name__=="__main__":
    main()
