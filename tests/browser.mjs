import assert from 'node:assert/strict';
import {domain, refine} from '../extensions/browser/domain.mjs';
const opts={enabled:true,excluded:['private.example']};
const tab={active:true,incognito:false,url:'https://name:pass@docs.example:123/test?query=sensitive#fragment'};
assert.equal(domain(tab,true,opts),'docs.example');
for (const patch of [{incognito:true},{active:false},{url:'file:///tmp/test'},{url:'https://sub.private.example./'}])
    assert.equal(domain({...tab,...patch},true,opts),null);
assert.equal(domain(tab,false,opts),null);
assert.equal(domain(tab,true,{}),null);
const activity={app:'firefox.desktop',state:'active',start:0,end:30};
const observations=[-1,10,20].map((start,i)=>({app:activity.app,start,end:(i+1)*10,domain:i+'.example'}));
assert.equal(refine(activity,observations).reduce((n,o)=>n+o.end-o.start,0),30);
assert.deepEqual(refine({...activity,state:'locked'},observations),[]);
assert.deepEqual(refine(activity,[...observations,...observations]),[]);
