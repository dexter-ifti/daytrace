import { tag, prerelease } from "./release.json";
export { tag, prerelease };
export const repo = "https://github.com/dexter-ifti/daytrace";
export const author = "https://github.com/dexter-ifti";
export const sponsor = "https://github.com/sponsors/dexter-ifti";
export const file = repo + "/blob/main/";
export const release = repo + "/releases/tag/" + tag;
// v0.2.0-rc.3 is 0.2.0rc3 in the changelog and RC3 in copy.
export const version = tag.slice(1).replace("-rc.", "rc");
export const label = tag.includes("-rc.")
  ? "RC" + tag.split("-rc.")[1]
  : version;
