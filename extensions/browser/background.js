import {domain} from './domain.mjs';
const api = globalThis.browser ?? chrome;
let serial = 0;
async function sample() {
    const request = ++serial;
    try {
        const options = await api.storage.local.get(['enabled','excluded']);
        if (options.enabled !== true) return;
        const win = await api.windows.getLastFocused();
        const [tab] = await api.tabs.query({active:true, windowId:win.id});
        const host = domain(tab, win.focused && !win.incognito, options);
        if (request === serial)
            await api.runtime.sendNativeMessage('local.daytrace.browser', {domain:host});
    } catch { /* unavailable host leaves an unknown gap */ }
}
api.tabs.onActivated.addListener(sample);
api.tabs.onUpdated.addListener((_id, change, tab) => {
    if (tab.active && change.url) sample();
});
api.windows.onFocusChanged.addListener(sample);
api.storage.onChanged.addListener(sample);
