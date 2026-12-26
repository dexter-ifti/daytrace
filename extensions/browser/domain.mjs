// Experimental only. No URL, title or tab ID crosses native messaging.
export function domain(tab, focused, options) {
    if (options.enabled !== true || !Array.isArray(options.excluded) ||
        !focused || tab?.active !== true || tab.incognito !== false) return null;
    try {
        const url = new URL(tab.url);
        if (!['https:', 'http:'].includes(url.protocol)) return null;
        const host = url.hostname.toLowerCase().replace(/\.$/, '');
        if (!/^[a-z0-9.-]+\.[a-z]{2,63}$/.test(host) || host.length > 253) return null;
        for (const raw of options.excluded) {
            const block = raw.trim().toLowerCase().replace(/\.$/, '');
            if (!/^[a-z0-9.-]+$/.test(block) || host === block || host.endsWith('.' + block)) return null;
        }
        return host;
    } catch { return null; }
}

// Inputs are half-open, confirmed epochs. Ambiguous overlaps fail closed.
export function refine(activity, observations) {
    if (activity.state !== 'active' || !['firefox.desktop', 'chromium.desktop'].includes(activity.app)) return [];
    const labels = [];
    let end = activity.start;
    for (const o of observations) {
        if (o.app !== activity.app || !o.domain) continue;
        const a = Math.max(o.start, activity.start), b = Math.min(o.end, activity.end);
        if (b <= a) continue;
        if (a < end) return [];
        labels.push({start:a, end:b, domain:o.domain});
        end = b;
    }
    return labels;
}
