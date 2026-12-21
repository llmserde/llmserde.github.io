// Commands remain readable and selectable if the clipboard is unavailable.
if (navigator.clipboard?.writeText) {
  for (const code of document.querySelectorAll('.install-page pre > code[data-copy], .quick-install pre > code[data-copy]')) {
    const pre = code.parentElement;
    const block = document.createElement('div');
    block.className = 'install-command';
    const button = document.createElement('button');
    button.type = 'button';
    button.setAttribute('aria-label', 'Copy ' + code.dataset.copy);
    button.textContent = 'Copy';
    const status = document.createElement('span');
    status.setAttribute('role', 'status');
    pre.replaceWith(block);
    block.append(pre, button, status);

    let timer;
    button.addEventListener('click', async () => {
      clearTimeout(timer);
      try {
        await navigator.clipboard.writeText(code.textContent.trimEnd());
        button.textContent = 'Copied';
        status.textContent = 'Copied ' + code.dataset.copy;
      } catch {
        const selection = window.getSelection();
        selection?.selectAllChildren(code);
        button.textContent = 'Copy manually';
        status.textContent = 'Clipboard access was denied. Copy the selected text manually.';
      }
      timer = setTimeout(() => {
        button.textContent = 'Copy';
        status.textContent = '';
      }, 3000);
    });
  }
}
