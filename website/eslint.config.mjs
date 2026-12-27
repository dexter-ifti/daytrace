import astro from "eslint-plugin-astro";
import ts from "typescript-eslint";
import js from "@eslint/js";
export default [
  { ignores: ["dist/**", ".astro/**", "artifacts/**"] },
  {
    ...js.configs.recommended,
    files: ["**/*.mjs"],
    languageOptions: {
      globals: {
        console: "readonly",
        fetch: "readonly",
        process: "readonly",
        AbortSignal: "readonly",
        document: "readonly",
        window: "readonly",
        navigator: "readonly",
        location: "readonly",
        URL: "readonly",
      },
    },
  },
  ...ts.configs.recommended.map((c) => ({ ...c, files: ["src/**/*.ts"] })),
  ...astro.configs.recommended,
  {
    files: ["**/*.astro"],
    languageOptions: { parserOptions: { parser: ts.parser } },
  },
];
