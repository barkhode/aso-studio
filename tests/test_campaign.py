"""Regression tests for campaign data, offline rendering and review safety."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts import artboard, campaign

ROOT = Path(__file__).resolve().parents[1]


def get_plan():
    return campaign.read(ROOT / 'assets/creative.json')


class BriefTests(unittest.TestCase):
    def test_brief_never_opens_unavailable_media(self):
        payload = json.dumps({'op':'campaign', 'args':[str(ROOT/'assets/creative.json'), '--brief']})
        for engine in [ROOT/'ASO-Studio.py', ROOT/'plugins/aso-studio/skills/aso-studio/scripts/studio.py']:
            result = subprocess.run([sys.executable, '-B', engine, 'api'], input=payload,
                                    text=True, check=True, capture_output=True)
            answer = json.loads(result.stdout)
            self.assertTrue(answer['ok'],answer)
            self.assertEqual(len({item['id'] for item in answer['result']}),3)

    def test_count_and_orientation(self):
        p=get_plan()
        self.assertEqual(campaign.validate(p),(1320,2868))
        p.update(platform='play', device='phone', orientation='landscape', art={})
        self.assertEqual(campaign.validate(p),(1920,1080))
        for n in (5,9):
            with self.assertRaises(ValueError):
                campaign.validate(dict(p, shots=p['shots'][:1]*n))

    def test_bad_paths_duplicate_locales_and_unknown_styles(self):
        p=get_plan()
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            m=folder/'locales.json'
            campaign.save(folder/'a.json',p)
            campaign.save(folder/'b.json',dict(p,locale='en-us'))
            for entries in (['a.json','b.json'],['../a.json'],['a.json',str(folder/'a.json')]):
                campaign.save(m,dict(plans=entries))
                with self.assertRaises(ValueError):
                    campaign.local_plans(m)
        with self.assertRaises(ValueError):
            campaign.validate(dict(p,styles={'../bad':{}}))
        with self.assertRaises(ValueError):
            campaign.validate(dict(p,locale='" onload="x'))

    def test_license_required_for_illustrations(self):
        p=get_plan()
        p.update(directions=['swiss','product','panorama'])
        for rights in ('','pending','unknown'):
            p['styles']={'panorama':{'artwork':'unsafe.png','rights':rights}}
            with self.assertRaises(ValueError):
                campaign.cards_for(p)

    def test_changed_claim_cannot_inherit_original_verification(self):
        lead=dict(get_plan()['shots'][0],verified=True,evidence="Calendar demo")
        for changes in ({'headline':'A new benefit'}, {'alt':'A new claim'}, {'label':'Five stars'}):
            shot=campaign.resolve_shot(dict(lead,treatments={'swiss':changes}),'swiss')
            self.assertFalse(shot['verified'])
        self.assertTrue(campaign.resolve_shot(lead,'swiss')['verified'])

    def test_geometry_includes_corner_cuts(self):
        args=('x', (300,300), [0,0,300,300])
        for focus,expected in (([0,0,20,20],False),([80,80,40,40],True)):
            _,area,ok=artboard.window(*args,focus,(0,0,100,100),(300,300),True)
            self.assertEqual(ok,expected)
            self.assertAlmostEqual(area,.785,places=3)
        for box in [[0,0,0,1],[0,0,302,5],[0,True,40,50]]:
            with self.assertRaises(ValueError):
                artboard.rect(box,(300,300))

    def test_all_eight_have_distinct_compositions_and_escaped_copy(self):
        plan=get_plan()
        plan['brand']['name']='</b><script>attack()</script>'
        plan['shots'][0]['headline']='<img src=x onerror=attack()>'
        results=set()
        for slug in campaign.direction.LIBRARY:
            others=[s for s in campaign.direction.LIBRARY if s!=slug]
            plan['directions']=[slug,*others[:2]]
            card=campaign.cards_for(plan)[0]
            body,stats=artboard.artboard(plan,card,0,plan["shots"][0],"data:",(1320,2868),(1320,2868))
            self.assertNotIn("<script>",body)
            self.assertNotIn("<img src=x",body)
            self.assertGreater(stats['visible'],.10)
            results.add(body)
        self.assertEqual(len(results),8)


@unittest.skipUnless(os.getenv('ASO_TEST_MEDIA')=='1','Enable ASO_TEST_MEDIA to render')
class OfflineCampaignTests(unittest.TestCase):
    def test_real_browser_export_repair_and_evidence_hold(self):
        from playwright.sync_api import sync_playwright
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
            folder=Path(tmp)
            plan=get_plan()
            plan.pop('art')
            plan.pop('variant')
            plan['directions']=['playful-3d','product','luxury']
            plan['title']='<script>attack()</script>'
            # Use a small target for the regression suite. Release checks render native sizes.
            from unittest.mock import patch
            from shutil import which
            exe=os.environ.get('ASO_CHROMIUM') or which('chromium') or which('google-chrome')
            browser=pw.chromium.launch(executable_path=exe)
            page=browser.new_page(offline=True,viewport={"width":330,"height":717})
            for index,shot in enumerate(plan['shots']):
                page.set_content(f'<body style="background:#123456;color:white"><h1>Day {index}</h1></body>')
                page.screenshot(path=str(folder/shot['file']))
                shot.update(verified=True,evidence="Reviewed demo day "+str(index))
            plan['shots'][0].update(crop=[0,0,330,300],focus=[120,500,80,80])
            plan['shots'][1]['verified']=False
            campaign.save(folder/'plan.json',plan)
            out=folder/'review'
            with patch.dict(campaign.creative.SCREENS,{'iphone':(330,717)}):
                result=campaign.campaign(page,folder/'plan.json',out)
            self.assertFalse(result["checks_passed"])
            self.assertEqual(result['status'],'DEMO ONLY')
            qa=campaign.read(out/'qa.json')
            self.assertEqual(qa["samples"][0],'#123456')
            for slug, report in qa["reports"].items():
                self.assertTrue(report["frames"][0]["focus_ok"])
                self.assertIn("fit",report["frames"][0]["repairs"])
                self.assertTrue(report["history"])
                self.assertFalse(report["evidence_ok"])
                self.assertNotEqual(report['variant']['sha256'],report['frames'][0]['sha256'])
                self.assertTrue((out/slug/'gallery.jpg').is_file())
            for name,digest in qa["files"].items():
                self.assertEqual(hashlib.sha256((out/name).read_bytes()).hexdigest(),digest)
            errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto((out/'review.html').as_uri())
            self.assertNotIn("<script>",page.content())
            for w in (350,1280):
                page.set_viewport_size({"width":w,"height":900})
                for key in ['night','v0','v1','v2','v3','v4','v5','d1','d2','day']:
                    page.locator('label[for="'+key+'"]').click()
                    self.assertTrue(page.evaluate('document.documentElement.scrollWidth<=innerWidth'),key)
                self.assertTrue(page.locator('.d2 .v5').is_visible())
            self.assertFalse(errors)
            browser.close()
