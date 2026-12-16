import json, unittest
from listing_photos import require_photo,paired_urls,MediaUnavailable

class ListingPhotos(unittest.TestCase):
 def test_no_fallback(self):
  good=dict(status='verified-public-source',imageUrl='/images/source-properties/abc.jpg')
  require_photo(good)
  for changes in [dict(isIllustration=True),dict(status='verified-original-illustration'),dict(imageUrl='/images/journal/test.svg'),dict(selection='developer-architectural-rendering'),dict(isTourPreview=True)]:
   with self.assertRaises(MediaUnavailable):require_photo({**good,**changes})

 def test_same_listing_only(self):
  src='https://example.org/house'
  hero='https://img.example.org/home.jpg'
  more='https://img.example.org/patio.jpg'
  unrelated='https://img.example.org/other.jpg'
  block=json.dumps({'@graph':[{'@type':'House','image':[unrelated]}, {'@type':'House','image':[hero,more,more,'https://img.example.org/illustration.jpg','https://other.example.org/stock.jpg']}]})
  page='<script type="application/ld+json">'+block+'</script>'
  self.assertEqual(paired_urls(page,src,hero),[more])
  self.assertEqual(paired_urls(page,src,'https://img.example.org/unmatched.jpg'),[])
