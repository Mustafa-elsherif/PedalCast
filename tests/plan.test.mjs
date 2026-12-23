import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {parse,summarize} from '../web/plan.mjs';
const data=parse(readFileSync('web/replay.csv','utf8'));
test('report excludes gaps instead of counting them as zero',()=>{
 assert.equal(data.size,92);
 assert.equal([...data.values()].flat().filter(Boolean).length,2168);
 for(const day of data.values())assert.ok(summarize(day,450,'forecast').mae>=0);
});
test('missed peaks compare against the selected threshold',()=>{
 const d=[null,{forecast:90,actual:110,hour:2}];
 assert.equal(summarize(d,100,'forecast').missed,1);
 assert.equal(summarize(d,80,'forecast').alerts,1);
});
