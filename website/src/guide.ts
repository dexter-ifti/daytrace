import { readFileSync } from "node:fs";
import { marked } from "marked";
import sanitize from "sanitize-html";
const read = (file: string) => readFileSync("../docs/" + file + ".md", "utf8");
const guide = read("USER_SETUP_GUIDE").replace(/^!\[.*$/gm, "");
export function part(title: string, source = guide) {
  const lines = source.split("\n");
  const index = lines.findIndex((line) => line.replace(/^#+ /, "") === title);
  if (index < 0) throw Error("Missing documentation section " + title);
  return lines
    .slice(index + 1)
    .join("\n")
    .split(/^#{1,3} /m)[0]
    .trim();
}
export const compatibility = read("compatibility")
  .split("\n")
  .filter((line) => line.startsWith("|"))
  .join("\n");
export const extension = read("extension")
  .split("\n")
  .slice(1)
  .join("\n")
  .replace("(compatibility.md)", "(#compatibility)");
// Separate mutually exclusive choices so Copy never runs both providers.
function commandBlocks(source: string) {
  return source.replace(
    /```sh\n([\s\S]*?)\n```/g,
    (block, commands: string) => {
      if (
        !/daytrace (integrations (setup|remove)|run --agent)|gnome-extensions (disable|uninstall)/.test(
          commands,
        )
      )
        return block;
      return commands
        .split("\n")
        .map((line) => "```sh\n" + line + "\n```")
        .join("\n\n");
    },
  );
}
export const markdown = (source: string) =>
  sanitize(marked.parse(commandBlocks(source), { async: false }), {
    allowedTags: sanitize.defaults.allowedTags.filter((t) => t !== "img"),
    allowedSchemes: ["https"],
    allowProtocolRelative: false,
  });
export const sections = [
  [
    "requirements",
    "System requirements",
    part("Set up DayTrace on Linux") +
      "\n\nLinux needs Python 3.12+, SQLite, time zone data and a systemd user session. The app uses GTK4, Libadwaita 1.4+ and PyGObject with Cairo. Desktop tracking requires GNOME Wayland.",
  ],
  ["verify", "Download and verify", part("Download and verify")],
  ["fedora", "Fedora installation", part("Fedora")],
  ["ubuntu", "Ubuntu installation", part("Ubuntu")],
  ["el", "RHEL 10 family installation", part("RHEL 10 family")],
  ["opensuse", "openSUSE installation", part("openSUSE")],
  ["arch", "Arch installation", part("Arch")],
  ["local", "User-local installation", part("Local archive")],
  ["launch", "First launch", part("Start the service and open the app")],
  [
    "desktop",
    "Privacy and desktop tracking",
    part("Configure before recording").split("All three desktop")[0] +
      "\n\n[Review storage and deletion controls](/privacy/).",
  ],
  [
    "extension",
    "GNOME extension setup",
    "All three desktop" +
      part("Configure before recording").split("All three desktop")[1],
  ],
  ["agents", "Agent integrations", part("Optional coding sessions")],
  ["remote", "Remote development", part("Optional remote import")],
  [
    "backup",
    "Data backup",
    "Pause collection. With the service running, create a private snapshot and list existing backups. These unencrypted files survive history deletion.\n\n```sh\ndaytrace pause\ndaytrace database backup\ndaytrace database backups\n```\n\n[Review backup and restore instructions](https://github.com/dexter-ifti/daytrace/blob/main/docs/privacy.md).",
  ],
  ["updates", "Updating", part("Updates")],
  ["remove", "Uninstallation", part("Removal and data deletion")],
  ["trouble", "Troubleshooting", part("If something fails")],
];
