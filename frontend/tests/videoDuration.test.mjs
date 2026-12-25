import { test } from 'node:test';
import assert from 'node:assert/strict';
import { chapterTime, videoTime } from '../src/utils/videoDuration.js';

test('video time shows whole seconds and handles courses longer than one hour', () => {
  assert.equal(videoTime(179.5), '02:59');
  assert.equal(videoTime('3601'), '1:00:01');
  assert.equal(videoTime(7), '00:07');
  for (const missing of [null, undefined, 0, -5, 'unknown']) assert.equal(videoTime(missing), '');
});

test('lesson documents do not add to chapter video time', () => {
  assert.equal(chapterTime([
    { video_url: 'a.mp4', duration: '175' },
    { video_url: '', duration: 50 },
    { video_url: 'b.mp4', duration: 180 },
  ]), '05:55');
  assert.equal(chapterTime([]), '');
});
