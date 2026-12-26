import {snapshot, post} from '../extensions/gnome-shell/collector.js';
import GLib from 'gi://GLib';
const cfg = {enabled:true, timeout:60, titles:false, excluded:['secret']};
let idle=0;
const win={get_title(){throw Error('title read');}};
const observe=(locked,w,app)=>snapshot(cfg,locked,{get_idletime:()=>idle},w,()=>({get_id:()=>app}));
if(observe(false,win,'a').app!=='a'||observe(false,null).state!=='none'||
    observe(true,win).state!=='locked'||observe(false,win,'secret').state!=='excluded')throw Error('focus');
idle=61000;
if(observe(false,win).state!=='idle')throw Error('idle');
const loop = new GLib.MainLoop(null,false);
let received;
post({state:'idle'},null,data=>{received=data;loop.quit();});
loop.run();
if(!received?.enabled)throw Error('no reply');
