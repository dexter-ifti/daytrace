// Injected Shell doubles for the actual extension class.
const connections = new Map();
let nextId = 0;
const signals = {
    connect(name, callback) {
        connections.set(++nextId, [name, callback]);
        return nextId;
    },
    disconnect(id) {
        if (!connections.delete(id)) throw Error('unknown handler');
    },
};
function fire(name, value) {
    for (const [key, fn] of [...connections.values()])
        if (key === name) fn(null, value);
}
let idle = 0;
let inhibited = 0;
const watches = new Map();
const monitor = {
    get_idletime: () => idle,
    add_idle_watch(_, cb) { watches.set(++nextId, cb); return nextId; },
    add_user_active_watch(cb) { watches.set(++nextId, cb); return nextId; },
    remove_watch(id) { watches.delete(id); },
};
const global = {display:{...signals,focus_window:{}}, backend:{get_core_idle_monitor:()=>monitor}};
let panels=0;
const St={Icon:class {}};
const PopupMenu={PopupMenuItem:class {label={};}};
const PanelMenu={Button:class {
    menu={addMenuItem(){}, addAction(){return {label:{},setSensitive(){}};},connect(){}};
    add_child(){}
    destroy(){panels--;}
}};
const Main = {panel:{addToStatusArea(){panels++;}},screenShield:{...signals,locked:false},sessionMode:{isLocked:false}};
const LoginManager = {getLoginManager:()=>signals};
const Shell = {WindowTracker:{get_default:()=>({get_window_app:()=>({get_id:()=>'demo'})})}};
class Extension {}
const seen = [];
let online = true;
function post(event, cancel, done) {
    if(event.op) {done({enabled:true,active:60000,running:2,desktop:true});return;}
    if (seen.at(-1)==='locked' && event.state==='active' && seen.length===3 && !event.reset) throw Error('resume continuity');
    seen.push(event.state);
    done(online ? {enabled:true,timeout:60,titles:false,excluded:[]} : null);
}
function exercise() {
    const ext = new DayTrace();
    for (let i=0;i<2;i++) {
        ext.enable();
        if (seen.at(-1)!=='active') throw Error('enable');
        ext._status('indicator');
        if(!ext._summary.label.text.includes('2 agents'))throw Error('indicator');
        fire('prepare-for-sleep',true);
        if(seen.at(-1)!=='locked')throw Error('sleep');
        fire('prepare-for-sleep',false);
        global.display.focus_window=null;
        fire('notify::focus-window');
        if(seen.at(-1)!=='none')throw Error('minimized');
        global.display.focus_window={};
        idle=70000;
        watches.get(ext._idle)();
        if(seen.at(-1)!=='idle')throw Error('idle');
        ext._session={get_cached_property:()=>({get_uint32:()=>inhibited})};
        inhibited=4;
        ext._send();
        if(seen.at(-1)!=='idle')throw Error('suspend inhibitor is not idle inhibitor');
        inhibited=12;
        ext._send();
        if(seen.at(-1)!=='passive')throw Error('kept awake');
        inhibited=0;
        idle=0;
        const active=watches.get(ext._active);
        watches.delete(ext._active);
        active();
        Main.screenShield.locked=true;
        fire('locked-changed');
        if(seen.at(-1)!=='locked')throw Error('lock');
        Main.screenShield.locked=false;
        online=false;
        fire('locked-changed');
        online=true;
        fire('notify::focus-window');
        if(seen.at(-1)!=='active')throw Error('reconnect');
        ext.disable();
        if(panels+watches.size+connections.size!==0)throw Error('leak');
    }
}
