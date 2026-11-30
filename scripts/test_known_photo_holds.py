import io,json,tempfile,unittest
from pathlib import Path
from PIL import Image
import property_media as media

class KnownPhotoHolds(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);(self.root/'operations').mkdir();source=Path(__file__).resolve().parents[1]/'operations/site-sop.json';(self.root/'operations/site-sop.json').write_text(source.read_text());self.calls=[]
 def tearDown(self):self.tmp.cleanup()
 def forbidden_fetch(self,url):self.calls.append(url);raise AssertionError('Restricted source must be held before any network/media fetch')
 def test_hall_hall_is_held_before_source_fetch(self):
  with self.assertRaisesRegex(media.MediaUnavailable,'hall-hall-linked-terms'):media.resolve('https://hallhall.com/property/roundtop-crossing/',self.root,fetch=self.forbidden_fetch)
  self.assertEqual(self.calls,[])
 def test_knight_frank_subdomain_is_held_even_with_prefetched_html(self):
  with self.assertRaisesRegex(media.MediaUnavailable,'knight-frank-linked-terms'):media.resolve('https://www.knightfrank.co.uk/theview/homes/example',self.root,raw='<meta property="og:image" content="https://cdn.example/image.jpg">',fetch=self.forbidden_fetch)
  self.assertEqual(self.calls,[])
 def test_serhant_listing_is_held_without_reinterpreting_rls(self):
  with self.assertRaisesRegex(media.MediaUnavailable,'serhant-rls-source-restriction'):media.resolve('https://serhant.com/properties/example',self.root,fetch=self.forbidden_fetch)
  self.assertEqual(self.calls,[])
 def test_known_holds_do_not_capture_nps_source_media(self):
  image=io.BytesIO();Image.new('RGB',(1800,1100),(42,80,55)).save(image,format='JPEG');payload=image.getvalue();source='https://www.nps.gov/grte/learn/historyculture/lsr.htm';photo='https://www.nps.gov/common/uploads/photo/example.jpg'
  def fetch(url):
   self.calls.append(url)
   if url==source:return ('<meta property="og:image" content="'+photo+'">').encode()
   if url==photo:return payload
   raise AssertionError('Unexpected asset')
  result=media.resolve(source,self.root,fetch=fetch,publisher='National Park Service; public-domain test fixture')
  self.assertEqual(result['sourceUrl'],source);self.assertEqual((result['width'],result['height']),(1600,900));self.assertEqual(self.calls,[source,photo])
 def test_unrelated_source_permissions_and_text_citations_are_retained(self):
  cfg=json.loads((self.root/'operations/site-sop.json').read_text());before=cfg['sources'];media.enforce_known_photo_holds('https://robbreport.com/shelter/homes-for-sale/example/',self.root);media.enforce_known_photo_holds('https://notknightfrank.com/story',self.root);after=json.loads((self.root/'operations/site-sop.json').read_text());self.assertEqual(before,after['sources']);self.assertTrue(all(h['textCitationAllowedByThisRecord']for h in after['sourceFeaturedMedia']['knownImageUseHolds']['holds']))
 def test_invalid_policy_cannot_silently_allow_source_fetch(self):
  (self.root/'operations/site-sop.json').write_text('{invalid')
  with self.assertRaisesRegex(media.MediaUnavailable,'policy unavailable'):media.resolve('https://hallhall.com/property/test/',self.root,fetch=self.forbidden_fetch)
  self.assertEqual(self.calls,[])
if __name__=='__main__':unittest.main()
