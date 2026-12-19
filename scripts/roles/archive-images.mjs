// Passed to Playwright's page.evaluate. Keep all dependencies inside this function.
export async function checkArchiveImages({ rows, origin, curated }) {
  const reviewed = new Map(curated.map(entry => [entry.slug, entry]));
  return Promise.all(rows.map(async ({slug, image}) => {
    const invalid = { slug, status: 'invalid-local-image-reference' };
    if (typeof image !== 'string' || !(image.startsWith('/images/') || image.startsWith('https://'))) return invalid;
    let url;
    try { url = new URL(image, origin); } catch { return invalid; }
    if (url.username || url.password || url.protocol !== 'https:') return invalid;
    if (url.origin === origin) {
      if (!url.pathname.startsWith('/images/')) return invalid;
    } else {
      // The public manifest alone cannot authorize a cross-origin image request.
      const record = reviewed.get(slug);
      if (!record || record.image !== image || !record.photos?.includes(image) ||
          !record.photoSource || !record.imageCredit) return invalid;
    }

    const im = new Image();
    im.referrerPolicy = 'no-referrer';
    im.src = url.href;
    let timer;
    try {
      await Promise.race([im.decode(), new Promise((_, reject) => {
        timer = setTimeout(() => reject(Error('image-timeout')), 12000);
      })]);
      const {naturalWidth: width, naturalHeight: height} = im;
      const status = width === 1600 && height === 900 ? 'passed'
        : width < 1600 || height < 900 ? 'native-below1600x900' : 'nonstandard1600x900-output';
      return {slug, image, width, height, status};
    } catch {
      return {slug, image, status: 'image-load-failed'};
    } finally {
      clearTimeout(timer);
    }
  }));
}
