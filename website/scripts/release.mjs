import { writeFile, readFile } from "node:fs/promises";
const tag = "v0.2.0-rc.2";
const project = "dexter-ifti/daytrace";
const required = [
  "daytrace-0.2.0-0.2.rc2.fc44.noarch.rpm",
  "daytrace_0.2.0rc2-1_all.deb",
  "daytrace-0.2.0rc2.tar.gz",
  "daytrace-0.2.0rc2.shell-extension.zip",
  "SHA256SUMS",
];
const path = "src/release.json";
const fallback = await readFile(path, "utf8").catch(() => null);
try {
  const response = await fetch(
    "https://api.github.com/repos/" + project + "/releases/tags/" + tag,
    { signal: AbortSignal.timeout(5000) },
  );
  if (!response.ok) throw Error("HTTP " + response.status);
  const r = await response.json();
  if (r.tag_name !== tag || !r.prerelease || r.draft)
    throw Error("Unexpected release");
  const assets = required.map((name) => {
    const url =
      "https://github.com/" +
      project +
      "/releases/download/" +
      tag +
      "/" +
      name;
    const asset = r.assets.find(
      (a) =>
        a.name === name &&
        a.browser_download_url === url &&
        a.state === "uploaded",
    );
    if (!asset || !/^sha256:[a-f0-9]{64}$/.test(asset.digest))
      throw Error("Missing release asset or digest");
    return { name, url, sha256: asset.digest.slice(7) };
  });
  const json =
    JSON.stringify(
      {
        tag,
        date: new Date(r.published_at).toISOString().slice(0, 10),
        assets,
      },
      null,
      2,
    ) + "\n";
  if (!fallback || process.argv.includes("--refresh"))
    await writeFile(path, json);
  else if (
    JSON.stringify(JSON.parse(fallback)) !== JSON.stringify(JSON.parse(json))
  )
    throw Error("Release changed, review before refreshing");
} catch (error) {
  if (!fallback || process.argv.includes("--refresh")) throw error;
  console.warn("Using checked-in RC2 manifest.", error.message);
}
