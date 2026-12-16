"""Publication gate and additional media from the exact listing."""
import hashlib, html, io, json, re
from urllib.parse import urljoin, urlsplit
from PIL import Image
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
    return []

def listing_gallery(media,root,fetch=get):
    require_photo(media)
    source=media.get("sourceUrl")
    hero=media.get("originalImageUrl")
    if not source or not hero: return []
    page=fetch(source).decode("utf8","replace")
    out=[]
    seen={media.get("originalImageSha256"),media.get("imageSha256")}
    for url in paired_urls(page,source,hero)[:8]:
        try:
            raw=fetch(url)
            digest=hashlib.sha256(raw).hexdigest()
            if digest in seen: continue
            with Image.open(io.BytesIO(raw)) as im:
                w,h=im.size
                if im.format not in ("JPEG","PNG","WEBP") or w<900 or h<550 or w*h>48000000: continue
                im.verify()
            seen.add(digest)
            out.append(dict(imageUrl=html.escape(url,quote=True),width=w,height=h,credit=media["credit"],
                            alt="Listing photograph "+str(len(out)+2),sourceUrl=source,imageSha256=digest))
        except (OSError,ValueError,Image.DecompressionBombError):
            continue
    return out
