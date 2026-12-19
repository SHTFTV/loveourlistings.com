import test from 'node:test';
import assert from 'node:assert/strict';
import { checkArchiveImages } from './archive-images.mjs';

const origin = 'https://www.loveourlistings.com';
const slug = 'archived-feature';
const photo = 'https://example.com/property.jpg';
const curated = [{slug, image:photo, photos:[photo], photoSource:'https://example.com/listing', imageCredit:'Photographer'}];

async function check(t, images, options = {}) {
  const fetched = [];
  const original = globalThis.Image;
  t.after(() => { if (original === undefined) delete globalThis.Image; else globalThis.Image = original; });
  globalThis.Image = class {
    async decode() {
      fetched.push(this.src);
      if (options.error) throw Error('decode');
      this.naturalWidth = options.width ?? 1600;
      this.naturalHeight = options.height ?? 900;
    }
  };
  const rows = images.map(image => ({ slug: options.slug ?? slug, image }));
  const results = await checkArchiveImages({rows, origin, curated:options.curated ?? curated});
  return {fetched, statuses:results.map(r => r.status)};
}

test('root-relative and absolute local paths both decode the exact image', async t => {
  const path = '/images/source-properties/a.jpg';
  const result = await check(t, [path, origin + path]);
  assert.deepEqual(result, {fetched:[origin + path,origin + path], statuses:['passed','passed']});
});
test('reject invalid paths and unrecognized external images before loading', async t => {
  const {fetched,statuses} = await check(t, [null,{},'//example.com/property.jpg','/images/../a.jpg',origin+'/other/a.jpg',origin+'.example.com/images/a.jpg','https://other@www.loveourlistings.com/images/x.jpg',photo + '?new', 'http://example.com/property.jpg']);
  assert.equal(fetched.length,0);
  assert.ok(statuses.every(status => status === 'invalid-local-image-reference'));
});
test('curated photos cannot be used for a different article', async t => {
  assert.deepEqual((await check(t,[photo],{slug:'another'})).fetched,[]);
});
test('missing credit or gallery does not authorize a remote source', async t => {
  assert.deepEqual((await check(t,[photo],{curated:[{slug,image:photo}]})).fetched,[]);
});
test('decode failure remains a failure', async t => {
  assert.deepEqual((await check(t,[photo],{error:true})).statuses,['image-load-failed']);
});
test('exactly matched curated photos must still meet the native dimensions', async t => {
  assert.deepEqual((await check(t,[photo],{width:1200})).statuses,['native-below1600x900']);
});
test('nonstandard output remains visible even if the source is larger', async t => {
  assert.deepEqual((await check(t,[photo],{width:1920,height:1080})).statuses,['nonstandard1600x900-output']);
});
