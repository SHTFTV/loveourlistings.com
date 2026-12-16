"""Publication gate and additional media from the exact listing."""
import hashlib, html, io, json, re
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

def paired_urls(page, source, hero):
    """Only use a gallery that contains the exact hero on the same source page."""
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
    return []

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
    urls = paired_urls(page,source,reference or hero)
    selected = {photo["imageUrl"]: photo for photo in (reviewed or {}).get("additionalReviewedPhotos", [])}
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
                if im.format not in ("JPEG","PNG","WEBP") or w<900 or h<550 or w*h>48000000: continue
                im.verify()
            photo = selected.get(url)
            if photo and (digest != photo["imageSha256"] or (w,h) != (photo["width"],photo["height"])):
                raise MediaUnavailable("Reviewed listing gallery photograph changed")
            seen.add(digest)
            out.append(dict(imageUrl=html.escape(url,quote=True),width=w,height=h,credit=media["credit"],
                            alt=photo["alt"] if photo else "Listing photograph "+str(len(out)+2),sourceUrl=source,imageSha256=digest))
        except (OSError,ValueError,Image.DecompressionBombError):
            continue
    if selected and len(out) != len(selected):
        raise MediaUnavailable("Incomplete reviewed listing gallery")
    return out
