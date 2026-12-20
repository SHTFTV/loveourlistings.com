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

 def test_agent_gallery_ends_before_related_listings(self):
  base='https://images.squarespace-cdn.com/content/v1/test/'
  urls=[base+n+'.jpg' for n in ['front','kitchen','other']]
  imgs=['<img data-src="'+u+'">' for u in urls]
  page='<div class="sqs-gallery"><div>'+imgs[0]+'</div>'+imgs[1]+'</div>'+imgs[2]
  self.assertEqual(paired_urls(page,'https://www.macleod-group.com/listings/test',urls[0]),[urls[1]])

 def test_broker_photo_identifiers_stay_on_one_property(self):
  base='https://www.brightlogic-estateagents.co.uk/CMMC/upload/'
  urls=[base+n+'.jpg' for n in ['1-1','1-2','2-1']]
  page=''.join('<img data-flickity-lazyload="'+u+'">' for u in urls)
  self.assertEqual(paired_urls(page,'https://www.charlesmccarthy.com/property/test/',urls[0]),[urls[1]])

 def test_auction_photo_group_excludes_staging(self):
  base='https://platinumluxuryauctions.com/wp-content/uploads/2026/11/'
  urls=[base+n+'.jpg' for n in ['Estate_Front','Estate_Inside','Estate_VirtuallyStaged','Other_Kitchen']]
  page='<meta property="og:image" content="'+urls[0]+'">'+''.join('<img data-nectar-img-src="'+u+'">' for u in urls[1:])
  self.assertEqual(paired_urls(page,'https://platinumluxuryauctions.com/listings/test/',urls[0]),[urls[1]])

 def test_agent_article_gallery_is_scoped_to_its_body(self):
  host='https://www.hawaiilife.com';hero='/optimized/v1/uploads/blog/1/hero/view.jpg/w1920.webp'
  frame='/optimized/v1/blog/wp/2026/11/inside.jpg/w1500.webp'
  img='<figure class="wp-block-image size-full"><img src="'+frame+'"></figure>'
  page='<figure class="ar-hero wrap"><img src="'+hero+'"></figure><div class="ar-body"><article class="ar-prose post-prose">'+img+'</article>'+img.replace('inside','unrelated')
  self.assertEqual(paired_urls(page,host+'/blog/test',host+hero),[host+frame])

 def test_fine_country_regional_galleries_retain_listing_id(self):
  for domain, folder in [('www.fineandcountry.co.uk','property'),('www.fineandcountry.fr','properties'),('www.fineandcountry.co.za','properties')]:
   with self.subTest(domain=domain):
    url='https://'+domain+'/agent/property-sale/house/4502473'
    prefix='https://cdn.members.nurtur.tech/'+folder+'/7/843/1642/'
    hero=prefix+'4502473/IMG_Front_hd.jpg'
    room=prefix+'4502473/IMG_Room_hd.jpg'
    other=prefix+'9123456/IMG_Other_hd.jpg'
    page=f'<link href="{url}" rel="canonical"><div id="property-images-slider"><div class="swiper-wrapper">'+''.join(f'<img data-src="{u}">' for u in [hero,room,other])+'<button'
    self.assertEqual(paired_urls(page,url,hero),[room])
    self.assertEqual(paired_urls(page,url,other),[])
    self.assertEqual(paired_urls(page,url.replace('4502473','9123456'),hero),[])

 def test_spence_willard_gallery_keeps_one_property_and_group(self):
  source='https://www.spencewillard.co.uk/listing/merstone-isle-of-wight-2/'
  folder='https://alto3-alto-media.s3.amazonaws.com/agency/home/Photo/[3]/'
  hero=folder+'front.jpg'; room=folder+'room.jpg'
  def link(url, group):
   return f'<a href="{url}\n" class="has-swipebox" data-fancybox="gallery-{group}">'
  page='Great Budbridge Manor'+link(hero,'abc')+link(room,'abc')+link(folder+'other.jpg','def')+link(folder.replace('/home/','/other/')+'front.jpg','abc')
  self.assertEqual(paired_urls(page,source,hero),[room])
  self.assertEqual(paired_urls(page,source,folder+'unpaired.jpg'),[])

 def test_morgan_aps_gallery_keeps_listing_id(self):
  source='https://www.morganaps.co.uk/full-details.php?id=1434444'
  folder='https://loopcrm.b-cdn.net/propertyimages/aaa-bbb/1434444/'
  hero=folder+'front.jpg'; room=folder+'room.jpg'
  page=f'<link rel="canonical" href="{source}">'+''.join(f'<li data-thumb="{u}">' for u in [hero,room,folder.replace('1434444','999999')+'outside.jpg'])
  self.assertEqual(paired_urls(page,source,hero),[room])
  self.assertEqual(paired_urls(page,source.replace('1434444','999999'),hero),[])

 def test_sparty_gallery_checks_property_label(self):
  source='https://finest.co.uk/property/sparty-lea-farm/'
  path='https://finest.co.uk/wp-content/uploads/2025/02/SLF_'
  hero=path+'023a-scaled.jpg'; room=path+'002.jpg'
  page=f'<link rel="canonical" href="{source}" />'+''.join(f'<img data-src="{u}" alt="{a}">' for u,a in [(hero,'Sparty Lea Farm'),(room,'Sparty Lea Farm'),(path+'099.jpg','Other home')])
  self.assertEqual(paired_urls(page,source,hero),[room])
