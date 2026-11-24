// Keep the existing 300-case viewer available in its original build modes.
(async () => {
  if (import.meta.env.MODE === 'human150') {
    await import('./human150-app.js');
  } else {
    const { default: body } = await import('./legacy-body.html?raw');
    document.body.innerHTML = body;
    document.title = 'StructureClaw · 工程综合版 v3';
    await import('./legacy-app.js');
  }
})();
