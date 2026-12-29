// Point the site at the newest published release. A stable release wins over a candidate.
import { writeFile, readFile } from "node:fs/promises";
const api = "https://api.github.com/repos/dexter-ifti/daytrace/releases";
const files = "https://github.com/dexter-ifti/daytrace/releases/download/";
// The order matches the download page.
const required = [
  /^daytrace-[\w.-]+\.fc\d+\.noarch\.rpm$/,
  /^daytrace_[\w.-]+_all\.deb$/,
  /^daytrace-[\d.]+(rc\d+)?\.tar\.gz$/,
  /^daytrace-[\w.]+\.shell-extension\.zip$/,
  /^SHA256SUMS$/,
];
// Appended after the required files when a release has them. RC3 and older do not.
const optional = [
  /^daytrace-[\w.-]+\.el\d+\.noarch\.rpm$/,
  /^daytrace-[\w.-]+\.suse\.noarch\.rpm$/,
  /^daytrace-[\w.-]+-any\.pkg\.tar\.zst$/,
];
const path = "src/release.json";
const fallback = await readFile(path, "utf8").catch(() => null);
try {
  const token = process.env.GITHUB_TOKEN;
  const response = await fetch(api + "?per_page=50", {
    headers: token ? { authorization: "Bearer " + token } : {},
    signal: AbortSignal.timeout(5000),
  });
  if (!response.ok) throw Error("HTTP " + response.status);
  const releases = (await response.json())
    .filter((r) => !r.draft && /^v\d+\.\d+\.\d+(-rc\.\d+)?$/.test(r.tag_name))
    .sort((a, b) => b.published_at.localeCompare(a.published_at));
  const r = releases.find((r) => !r.prerelease) ?? releases[0];
  if (!r) throw Error("No published release");
  const tag = r.tag_name;
  const present = optional.filter((p) => r.assets.some((a) => p.test(a.name)));
  const assets = [...required, ...present].map((pattern) => {
    const matches = r.assets.filter((a) => pattern.test(a.name));
    const [asset] = matches;
    if (
      matches.length !== 1 ||
      asset.state !== "uploaded" ||
      asset.browser_download_url !== files + tag + "/" + asset.name ||
      !/^sha256:[a-f0-9]{64}$/.test(asset.digest)
    )
      throw Error("Unexpected assets in " + tag);
    return {
      name: asset.name,
      url: asset.browser_download_url,
      sha256: asset.digest.slice(7),
    };
  });
  const manifest = {
    tag,
    prerelease: r.prerelease,
    date: new Date(r.published_at).toISOString().slice(0, 10),
    assets,
  };
  await writeFile(path, JSON.stringify(manifest, null, 2) + "\n");
  console.log("Website release " + tag);
} catch (error) {
  if (!fallback || process.argv.includes("--refresh")) throw error;
  console.warn("Using the checked-in release manifest.", error.message);
}
