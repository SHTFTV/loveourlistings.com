"""Publication gate and additional media from the exact listing."""
import hashlib, html, io, json, re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from PIL import Image, ImageChops, ImageOps, ImageStat
from property_media import MediaUnavailable, GENERIC, get

def require_photo(media):
    if (not media or media.get("status") != "verified-public-source"
        or media.get("isIllustration") or media.get("isTourPreview")
        or media.get("generatedThisRun")
        or not media.get("imageUrl","").startswith("/images/source-properties/")
        or re.search(r"illustration|rendering|floor.?plan|concept|generated|stock.photo|\.svg", " ".join(
            str(media.get(k,"")) for k in ("selection","imageUrl","originalImageUrl","sourceImageAlt")),re.I)):
        raise MediaUnavailable("Real listing photography required. Hold for exact-property source review.")

class SquarespaceListingGallery(HTMLParser):
    def __init__(self):
        super().__init__()
        self.depth = 0
        self.groups = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "div":
            if self.depth:
                self.depth += 1
            elif "sqs-gallery" in (attrs.get("class") or "").split():
                self.depth = 1
                self.groups.append([])
        if self.depth and tag == "img":
            url = attrs.get("data-src") or ""
            if url.startswith("https://images.squarespace-cdn.com/content/v1/") and not GENERIC.search(url):
                self.groups[-1].append(url)

    def handle_endtag(self, tag):
        if self.depth and tag == "div":
            self.depth -= 1

def paired_urls(page, source, hero):
    """Only use a gallery that contains the exact hero on the same source page."""
    if source == "https://www.lodestoneproperty.co.uk/property/stunning-small-estate-in-the-chew-valley/" and f'<link rel="canonical" href="{source}"' in page and "Springfield Farm" in page:
        frames = re.findall(r'<a href="(https://alto5-alto-media[.]s3[.]amazonaws[.]com/[a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+/Photo/%5B3%5D/[a-zA-Z0-9_-]+[.]jpg)" class="propertyhive-main-image" title="" data-fancybox="gallery-445884"', page)
        if hero in frames:
            return list(dict.fromkeys(url for url in frames if url != hero))
    if source == "https://www.yorkestates.co.uk/sales/harrowby-street2":
        payload = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
        if payload:
            entry = json.loads(payload[1]).get("props", {}).get("pageProps", {}).get("entry", {})
            if entry.get("id") == "18182" and entry.get("uri") == "sales/harrowby-street2":
                prefix = "https://ca1-yst.edcdn.com/Properties/43-Harrowby-Street/_c960x600/"
                frames = [frame["url"].replace("/_c960x600/", "/") for frame in entry.get("propertyImages", [])
                          if frame.get("url", "").startswith(prefix)]
                if hero in frames:
                    return [url for url in frames if url != hero]
    if source == "https://finest.co.uk/property/sparty-lea-farm/" and f'<link rel="canonical" href="{source}"' in page:
        frames = re.findall(r'<img [^>]*data-src="(https://finest[.]co[.]uk/wp-content/uploads/2025/02/SLF_[0-9]+[a-z]?(?:-scaled)?[.]jpg)"[^>]*alt="Sparty Lea Farm"', page)
        if hero in frames:
            return list(dict.fromkeys(u for u in frames if u != hero))
    if source == "https://www.morganaps.co.uk/full-details.php?id=1434444" and f'<link rel="canonical" href="{source}">' in page:
        frames = re.findall(r'data-thumb="(https://loopcrm[.]b-cdn[.]net/propertyimages/[a-f0-9-]+/1434444/[^"/]+[.]jpg)"', page)
        if hero in frames:
            return list(dict.fromkeys(u for u in frames if u != hero))
    if source == "https://www.spencewillard.co.uk/listing/merstone-isle-of-wight-2/" and "Great Budbridge Manor" in page:
        galleries = {}
        for url, group in re.findall(r'<a href="(https://alto3-alto-media[.]s3[.]amazonaws[.]com/[^/"]+/[^/"]+/Photo/\[3\]/[A-Za-z0-9_-]+[.]jpg)\s*" class="has-swipebox" data-fancybox="(gallery-[a-z0-9]+)"', page):
            galleries.setdefault(group, []).append(url)
        for frames in galleries.values():
            if hero in frames:
                folder = hero.rsplit("/", 1)[0] + "/"
                return list(dict.fromkeys(u for u in frames if u != hero and u.startswith(folder)))
    if (source == "https://bandaproperty.com/project/the-westminster-residence/"
            and hero == "https://bandaproperty.com/wp-content/uploads/2026/09/DSCF9107-scaled.jpg"
            and f'<link rel="canonical" href="{source}"' in page
            and f'<meta property="og:image" content="{hero}"' in page):
        frames = re.findall(r'<img class="item__image" src="(https://bandaproperty[.]com/wp-content/uploads/2026/09/DSCF(?:9780|8896|8970|9529)-1388x905[.]jpg)"', page)
        return list(dict.fromkeys(frames))
    if (source == "https://theamericandeveloper.com/news/portofino-tower-miami-beach-penthouse-listing/"
            and f'<link rel="canonical" href="{source}">' in page):
        story = re.search(r'<section class="gal" aria-label="Photo gallery"[^>]*>(.*?)</section>', page, re.S)
        if story:
            frames = re.findall(r'<img src="(/assets/story-images/2026-12-12-portofino-tower-miami-beach-penthouse-listing-[a-z-]+[.]webp)" alt="[^"]*Credit: Luxhunters Productions/ONE Sotheby\x27s International Realty[.]"', story[1])
            urls = [urljoin(source, x) for x in frames]
            if hero in urls:
                return list(dict.fromkeys(url for url in urls if url != hero))
    if source == "https://smalltownproperties.com/property/lawrence-103-lawrence-mississippi/125408/" and "81 Cajun Corner Lane" in page:
        # The broker lists only three photos in JSON-LD. Restrict the rest
        # to full-size frames under the exact same listing gallery ID.
        frames = re.findall(r'data-full="(https://images[.]realstack[.]com/w1920xh1440/uploads/user/4012/gallery-file/a9759fbd-5e4c-4f25-912b-20d83110d37e/[0-9a-f]{16}[.]jpg)"', page)
        if hero in frames:
            return list(dict.fromkeys(url for url in frames if url != hero))
    if source == "https://www.brandproperty.com.au/property?property_id=1901508%2F2164-hawkesbury-river-bar-point":
        # The full-size social image and lightbox rendition share a property-specific file identifier.
        frames = re.findall(r'<a href="(https://base64[.]eagleagent[.]com[.]au/[^"]+)" class="swipebox" rel="[^"]+" title="2164 Hawkesbury River, Bar Point"', page)
        if (hero.startswith("https://base64.eagleagent.com.au/") and f'<meta property="og:image" content="{hero}"' in page
                and any(frame.rsplit("/",1)[-1] == hero.rsplit("/",1)[-1] for frame in frames)):
            return list(dict.fromkeys(frame for frame in frames if frame.rsplit("/",1)[-1] != hero.rsplit("/",1)[-1]))
    if source == "https://www.amirprestige.com.au/sale/qld/gold-coast/sorrento/residential/house/8877213" and "14 Kerry Court, Sorrento" in page:
        for group in re.findall(r'<swiper-container\b[^>]*>(.*?)</swiper-container>', page, re.S):
            frames = re.findall(r'<img\s+src="(https://phimg[.]reapit[.]website/[a-f0-9]{40})"', group)
            if hero in frames:
                return list(dict.fromkeys(frame for frame in frames if frame != hero))
    if source == "https://strathalbyn.eldersrealestate.com.au/rural/sale/208-finniss-clayton-road-finniss-sa-5255-300P206663/" and "208 Finniss-Clayton Road" in page:
        frames = re.findall(r'<a class="property__carousel-link"\s+href="(https://images[.]sales[.]reapit[.]com[.]au/22359/listing/300P206663/photo/d/[0-9]+[.]jpg[?]wm=0)"', page)
        if hero in frames:
            return list(dict.fromkeys(frame for frame in frames if frame != hero))
    if source == "https://www.baileykempsnelson.com/listings/720-hampel-road-palmer-21456780" and hero == "https://cdn.rechat.com/053ec8a743a11d5d223087c4b1580a93.jpg" and "720 Hampel Road photo 2" in page:
        gallery = ["https://cdn.rechat.com/053ec8a743a11d5d223087c4b1580a93.jpg","https://cdn.rechat.com/f99665a30ef941ebd5b279b4062058e8.jpg","https://cdn.rechat.com/441de7829343530d8c48fb1e919a0353.jpg","https://cdn.rechat.com/479c3366674e9adae03dff260f135923.jpg"]
        if all(frame in page for frame in gallery):
            return gallery[1:]
    if source == "https://www.thineagency.com/property/10203-collins-ave-bal-harbour-fl-33154-a12128676" and hero == "https://www.thineagency.com/retsmedias/2/572198620/0.jpg" and "10203 Collins Ave #UPH01" in page:
        gallery = ["https://www.thineagency.com/retsmedias/2/572198620/0.jpg","https://www.thineagency.com/retsmedias/2/572198620/1.jpg","https://www.thineagency.com/retsmedias/2/572198620/2.jpg","https://www.thineagency.com/retsmedias/2/572198620/3.jpg","https://www.thineagency.com/retsmedias/2/572198620/4.jpg"]
        if all(frame in page for frame in gallery):
            return gallery[1:]
    if source == "https://www.ranchflip.com/ranch/1002543/pine-ridge-ranch-bayfield-la-plata-county-colorado" and "2500 CR 505" in page and "Hayden Outdoors" in page:
        frames = re.findall(r'https://cdn\.landflip\.com/listings/1002543/pine-ridge-ranch-bayfield-la-plata-county-colorado-[a-z0-9]+_hero\.webp',page)
        if hero in frames:
            return list(dict.fromkeys(frame for frame in frames if frame != hero))
    for block in re.findall(r'<script\b[^>]*type=["\x27]application/ld\+json["\x27][^>]*>(.*?)</script>',page,re.I|re.S):
        try:
            obj=json.loads(block)
        except ValueError:
            continue
        for item in obj if isinstance(obj,list) else [obj]:
            if not isinstance(item,dict): continue
            for node in [item]+(item.get("@graph") if isinstance(item.get("@graph"),list) else []):
                if not isinstance(node,dict) or node.get("@type") not in ("House","Apartment","Residence","SingleFamilyResidence","RealEstateListing","Accommodation","Product"): continue
                imgs=node.get("image")
                if not isinstance(imgs,list): continue
                urls=[]
                for image in imgs:
                    if isinstance(image,dict): image=image.get("contentUrl") or image.get("url")
                    if not isinstance(image,str) or not image: continue
                    url=urljoin(source,html.unescape(image))
                    if url.startswith("https://") and urlsplit(url).hostname==urlsplit(hero).hostname and not GENERIC.search(url) and not re.search(r"illustrat|rendering|floor.?plan|\.svg",url,re.I):
                        urls.append(url)
                if hero in urls: return list(dict.fromkeys(u for u in urls if u!=hero))
    if urlsplit(source).hostname in ("www.fineandcountry.co.uk", "www.fineandcountry.fr", "www.fineandcountry.co.za") and "/property-sale/" in urlsplit(source).path:
        listing_id = urlsplit(source).path.rstrip("/").rsplit("/", 1)[-1]
        if listing_id.isdigit() and f'<link href="{source}" rel="canonical">' in page:
            gallery = re.search(r'id="property-images-slider".*?class="swiper-wrapper">(.*?)<button', page, re.S)
            if gallery:
                frame = rf'<img data-src="(https://cdn[.]members[.]nurtur[.]tech/propert(?:y|ies)/(?:[0-9]+/){{3}}{listing_id}/IMG_[A-Za-z0-9]+_hd[.]jpg)"'
                urls = re.findall(frame, gallery[1])
                if hero in urls:
                    return list(dict.fromkeys(url for url in urls if url != hero))
    if urlsplit(source).hostname == "sothebysrealty.ca":
        groups = re.findall(r'<div class="listing_images">((?:<div\s+data-large="[^"]+"[^>]*></div>)+)</div>', page)
        for group in groups:
            urls = [html.unescape(u) for u in re.findall(r'data-large="([^"]+)"', group)]
            if hero in urls:
                return list(dict.fromkeys(url for url in urls if url != hero and
                    url.startswith("https://img.gtsstatic.net/reno/imagereader.aspx?option=N&permitphotoenlargement=false&")))
    if urlsplit(source).hostname == "www.toptenrealestatedeals.com":
        # The featured-property slider ends before the related properties section.
        groups = re.findall(r'<div class="featured__home--gallery [^"]*">(.*?)<!--Ends content slider condition-->', page, re.S)
        for group in groups:
            urls = [html.unescape(u) for u in re.findall(r'<a href="([^"]+)"[^>]*data-fancybox="gallery"', group)]
            if hero in urls:
                return list(dict.fromkeys(u for u in urls if u != hero and
                    u.startswith("https://www.toptenrealestatedeals.com/wp-content/uploads/") and not GENERIC.search(u)))
    if urlsplit(source).hostname == "www.macleod-group.com" and urlsplit(source).path.startswith("/listings/"):
        gallery = SquarespaceListingGallery()
        gallery.feed(page)
        for urls in gallery.groups:
            if hero in urls:
                return list(dict.fromkeys(u for u in urls if u != hero))
    if (urlsplit(source).hostname == "platinumluxuryauctions.com"
        and urlsplit(source).path.startswith("/listings/")):
        primary = re.search(r'<meta property="og:image" content="([^"]+)"',page)
        if primary and html.unescape(primary[1]) == hero:
            folder, filename = hero.rsplit("/",1)
            property_prefix = filename.split("_")[0]
            if "_" in filename and folder.startswith("https://platinumluxuryauctions.com/wp-content/uploads/"):
                images = re.findall(r'<img\b[^>]*data-nectar-img-src="([^"]+)"',page)
                return list(dict.fromkeys(u for u in images if u != hero and
                    u.startswith(folder+"/"+property_prefix+"_") and not GENERIC.search(u)
                    and not re.search(r"stage|render|floor.?plan",u,re.I)))
    brightlogic_agencies = {"www.charlesmccarthy.com": "CMMC", "ccmproperty.com": "CCMP"}
    agency = brightlogic_agencies.get(urlsplit(source).hostname)
    if agency and urlsplit(source).path.startswith("/property/"):
        gallery = re.findall(rf'data-flickity-lazyload="(https://www[.]brightlogic-estateagents[.]co[.]uk/{agency}/upload/[0-9]+-[0-9]+[.]jpg)"',page)
        if hero in gallery:
            listing_prefix = hero.rsplit("-",1)[0]+"-"
            return list(dict.fromkeys(u for u in gallery if u != hero and u.startswith(listing_prefix)))
    if source == "https://www.waldrealestate.com/property/500-c-grand-street-apt-2e/":
        frames = re.findall(r'data-srcset="([^"]+)"', page)
        urls = [u for frame in frames for u in re.findall(
            r'(https://www[.]waldrealestate[.]com/wp-content/uploads/2026/12/500C_Grand_Street_2E_[A-Za-z0-9_-]+-2048x1365[.]jpg) 2048w', frame)]
        if hero in urls:
            return list(dict.fromkeys(u for u in urls if u != hero and not GENERIC.search(u)))
    if urlsplit(source).hostname == "www.hawaiilife.com" and urlsplit(source).path.startswith("/blog/"):
        feature = re.search(r'<figure class="ar-hero [^"]*">.*?<img src="([^"]+)".*?</figure>\s*<div class="ar-body"><article class="ar-prose post-prose">(.*?)</article>', page, re.S)
        if feature:
            # The agency's newer editor stores inline photos in its own S3
            # gallery. Require the same article, hero and exact project title.
            title=re.search(r'<h1\b[^>]*>(.*?)</h1>',page,re.S)
            if title:
                label=' '.join(html.unescape(re.sub('<[^>]+>', ' ', title[1])).split())
                direct=[]
                for tag in re.findall(r'<img\b[^>]*>',feature[2]):
                    src=re.search(r'\bsrc="(https://hawaii-life-next\.s3\.us-west-2\.amazonaws\.com/uploads/blog/editor/hero/[a-f0-9]{32}\.(?:jpg|jpeg|png))"',tag)
                    alt=re.search(r'\balt="([^"]+)"',tag)
                    if src and alt and label and html.unescape(alt[1]).strip()==label:
                        direct.append(src[1])
                if direct and (urljoin(source, feature[1]) == hero or hero in direct):
                    return list(dict.fromkeys(frame for frame in direct if frame != hero))
            if urljoin(source, feature[1]) != hero:
                return []
            frames = re.findall(r'<figure class="wp-block-image [^"]*">\s*<img src="(/optimized/v1/blog/wp/[^"]+)"',feature[2])
            return list(dict.fromkeys(urljoin(source,u) for u in frames if not GENERIC.search(u)))
    return []

def reviewed_gallery(root, source, hero, reviewed, page, fetch):
    """Use only frames an editor viewed and paired with this exact listing.

    Each frame's own file ID must still appear on the listing page, on the
    property story, or on a supporting listing page cited by the reviewed record.
    The Rowland Place press folder is linked from the release through a tracker,
    so its frames must share the photographer's folder with the hero and the
    release must name him.
    """
    path = root / "operations/reviewed-galleries.json"
    if not path.exists() or not reviewed or reviewed.get("media", {}).get("sourceUrl") != source:
        return []
    frames = json.loads(path.read_text()).get(source, [])
    if not frames or frames[0] != hero:
        return []
    cited = [reviewed.get("item", {}).get("url")] + [s["url"] for s in reviewed.get("supportingSources", [])]
    pages = [page] + [fetch(u).decode("utf8", "replace") for u in dict.fromkeys(cited) if u and u != source]
    text = html.unescape("\n".join(pages)).replace("\\/", "/")
    press = "https://www.dropbox.com/scl/fo/ttarm0l7fj4fnzf9kg0gs/"
    for frame in frames[1:]:
        if frame.startswith(press):
            if not hero.startswith(press) or "Tony Sica" not in text:
                raise MediaUnavailable("Press folder pairing changed")
            continue
        token = frame.rsplit("/", 1)[-1]
        if token == "1900xxs.jpg":
            token = frame.split("/listing_images/", 1)[1].split("/je/")[0]
        if token not in text:
            raise MediaUnavailable("Reviewed gallery photograph missing from exact listing page")
    return frames[1:]

def verified_frames(page, source, media):
    """Match editorial picks to this listing's own gallery before downloading."""
    from urllib.parse import unquote
    hosts = {
        "www.ranchflip.com": "cdn.landflip.com",
        "movewithmomentum.com": ("cdn.photos.sparkplatform.com" if "/idx-beaches/" in source else "cdn.movewithmomentum.com"),
    }
    domain = urlsplit(source).hostname
    listing = unquote(html.unescape(page)).replace("\\/", "/")
    frames = []
    for url in media["reviewedFrames"][:8]:
        parsed = urlsplit(url)
        if (domain not in hosts or parsed.scheme != "https" or parsed.netloc != hosts[domain]
                or parsed.query or parsed.fragment or ".." in parsed.path or GENERIC.search(url)):
            raise MediaUnavailable("Unrecognized listing photo origin")
        if domain == "www.ranchflip.com":
            number = source.split("/ranch/")[-1].split("/")[0]
            if not parsed.path.startswith("/listings/" + number + "/"):
                raise MediaUnavailable("Ranch photo listing ID mismatch")
        if domain == "movewithmomentum.com" and parsed.path.rsplit("/",1)[0] != urlsplit(media["reviewedFrames"][0]).path.rsplit("/",1)[0]:
            raise MediaUnavailable("MLS gallery mismatch")
        if url in listing:
            frames.append(url)
    frames = list(dict.fromkeys(frames))
    if len(frames) < 2:
        raise MediaUnavailable("Missing exact listing frames on current source")
    return frames

def listing_gallery(media,root,fetch=get,reviewed=None):
    require_photo(media)
    source=media.get("sourceUrl")
    hero=media.get("originalImageUrl")
    if not source or not hero: return []
    page=fetch(source).decode("utf8","replace")
    out=[]
    seen={media.get("originalImageSha256"),media.get("imageSha256")}
    press = (reviewed or {}).get("media", {})
    reference = press.get("sourceGalleryImageUrl")
    if reference:
        if (urlsplit(source).hostname != "www.toptenrealestatedeals.com"
            or urlsplit(hero).hostname != "dl.dropboxusercontent.com"):
            raise MediaUnavailable("Unknown press-kit source pairing")
        # Compare the native press file to the corresponding frame in the article slider.
        if reference not in page or urlsplit(reference).hostname != urlsplit(source).hostname:
            raise MediaUnavailable("Source gallery reference missing")
        original, derivative = fetch(hero), fetch(reference)
        if (hashlib.sha256(original).hexdigest() != press.get("originalImageSha256") or
            hashlib.sha256(derivative).hexdigest() != press.get("sourceGalleryImageSha256")):
            raise MediaUnavailable("Reviewed press-kit or source gallery bytes changed")
        with Image.open(io.BytesIO(original)) as full, Image.open(io.BytesIO(derivative)) as web:
            if abs(full.width/full.height - web.width/web.height) > 0.02:
                raise MediaUnavailable("Press-kit photograph has a different aspect ratio")
            images = [ImageOps.exif_transpose(im).convert("RGB").resize((64,64), Image.Resampling.LANCZOS) for im in (full,web)]
            difference = ImageStat.Stat(ImageChops.difference(*images)).mean
            if max(difference) > 4:
                raise MediaUnavailable("Press-kit photograph differs from the source gallery")
    if press.get("reviewedFrames"):
        frames = verified_frames(page,source,press)
        if hero not in frames:
            raise MediaUnavailable("Listing hero changed")
        urls = [frame for frame in frames if frame != hero]
    else:
        urls = paired_urls(page,source,reference or hero) or reviewed_gallery(root,source,hero,reviewed,page,fetch)
    selected = {photo["imageUrl"]: photo for photo in (reviewed or {}).get("additionalReviewedPhotos", [])}
    # Independently licensed views of the same building on separate Commons file pages.
    if (source == 'https://commons.wikimedia.org/wiki/File%3ANo_1_Hyde_Park%2C_London.jpg'
        and hero == 'https://upload.wikimedia.org/wikipedia/commons/9/93/No_1_Hyde_Park%2C_London.jpg'
        and (reviewed or {}).get("propertyId") == 'one-hyde-park-knightsbridge-duplex'):
        gallery_source = 'https://commons.wikimedia.org/wiki/File%3AOne_Hyde_Park_-_Knightsbridge_%2820826078708%29.jpg'
        frame = 'https://upload.wikimedia.org/wikipedia/commons/7/7c/One_Hyde_Park_-_Knightsbridge_%2820826078708%29.jpg'
        if set(selected) != {frame} or selected[frame].get("sourceUrl") != gallery_source:
            raise MediaUnavailable("Unrecognized One Hyde Park photograph")
        evidence = fetch(gallery_source).decode("utf8", "replace")
        if not all(key in evidence for key in (frame, "Elliott Brown", "creativecommons.org/licenses/by-sa/2.0/", "One Hyde Park")):
            raise MediaUnavailable("One Hyde Park source or licence evidence changed")
        urls = [frame]
    if selected:
        if not selected.keys() <= set(urls):
            raise MediaUnavailable("Reviewed gallery photograph missing from exact listing gallery")
        urls = list(selected)
    for url in urls[:8]:
        try:
            raw=fetch(url)
            digest=hashlib.sha256(raw).hexdigest()
            if digest in seen: continue
            with Image.open(io.BytesIO(raw)) as im:
                w,h=im.size
                extension = {"JPEG":"jpg","PNG":"png","WEBP":"webp"}.get(im.format)
                if im.format not in ("JPEG","PNG","WEBP") or w<900 or h<550 or w*h>48000000: continue
                im.verify()
            photo = selected.get(url)
            if photo and (digest != photo["imageSha256"] or (w,h) != (photo["width"],photo["height"])):
                raise MediaUnavailable("Reviewed listing gallery photograph changed")
            local = "/images/source-properties/"+digest+"."+extension
            path = root/"public"/local.lstrip("/")
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw)
            seen.add(digest)
            out.append(dict(localImageUrl=local,imageUrl=html.escape(url,quote=True),width=w,height=h,credit=photo["credit"] if photo and photo.get("sourceUrl") != source and photo.get("credit") else media["credit"],
                            alt=photo["alt"] if photo else "Listing photograph "+str(len(out)+2),sourceUrl=photo.get("sourceUrl",source) if photo else source,imageSha256=digest))
        except (OSError,ValueError,Image.DecompressionBombError):
            continue
    if selected and len(out) != len(selected):
        raise MediaUnavailable("Incomplete reviewed listing gallery")
    return out
