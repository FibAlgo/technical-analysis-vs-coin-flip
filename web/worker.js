// One Python in the background. page.js starts several of them, each counts its own share of the made-up markets.
let python;

self.onmessage = async ({ data: { id, type, arg, files, scripts, glue, places } }) => {
  try {
    if (type === 'start') {
      let problem;
      for (const { url, library } of places) {
        try {
          const { loadPyodide } = await import(url + 'pyodide.mjs');
          python = await loadPyodide(library ? { indexURL: url, stdLibURL: library } : { indexURL: url });
          break;
        } catch (e) {
          problem = e;
        }
      }
      if (!python) throw problem;
      for (const [name, text] of Object.entries(scripts)) python.FS.writeFile('/' + name, text);
      python.runPython(glue);
      return self.postMessage({ id });
    }
    for (const { name, bytes } of files || []) python.FS.writeFile('/charts/' + name, bytes);
    self.postMessage({ id, out: JSON.parse(python.globals.get(type)(JSON.stringify(arg ?? null))) });
  } catch (e) {
    self.postMessage({ id, error: String((e && e.message) || e) });
  }
};
