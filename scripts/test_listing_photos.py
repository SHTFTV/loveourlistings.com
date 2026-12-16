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

 def test_sothebys_listing_gallery_requires_exact_hero(self):
  base='https://img.gtsstatic.net/reno/imagereader.aspx?option=N&permitphotoenlargement=false&w=1800&imageurl=//openapi.images.anywhere.re/'
  hero=base+'front'; patio=base+'patio'
  page='<div class="listing_images"><div data-large="'+hero+'"></div><div data-large="'+patio+'"></div></div>'
  self.assertEqual(paired_urls(page,'https://sothebysrealty.ca/en/property/a',hero),[patio])
  self.assertEqual(paired_urls(page,'https://sothebysrealty.ca/en/property/a',base+'other'),[])

 def test_press_gallery_does_not_include_related_homes(self):
  base='https://www.toptenrealestatedeals.com/wp-content/uploads/'
  hero=base+'house.jpg';inside=base+'dining.jpg';other=base+'other.jpg'
  def link(u):return '<a href="'+u+'" data-fancybox="gallery">'
  page='<div class="featured__home--gallery group">'+link(hero)+link(inside)+'</div><!--Ends content slider condition-->'+link(other)
  self.assertEqual(paired_urls(page,'https://www.toptenrealestatedeals.com/house',hero),[inside])
  self.assertEqual(paired_urls(page,'https://www.toptenrealestatedeals.com/house',other),[])
