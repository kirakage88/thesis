// Redraws a card by changing only what differs. A slider being dragged and a button being pressed stay the same
// element; rebuilding the card under the pointer would drop the drag or lose the click.
export function morph(old: Node, fresh: Node): void {
  if (old.nodeName !== fresh.nodeName || old.childNodes.length !== fresh.childNodes.length) {
    (old as ChildNode).replaceWith(fresh);
    return;
  }
  if (old instanceof Element && fresh instanceof Element) {
    for (const { name } of [...old.attributes]) if (!fresh.hasAttribute(name)) old.removeAttribute(name);
    for (const { name, value } of [...fresh.attributes]) if (old.getAttribute(name) !== value) old.setAttribute(name, value);
    // Once a field was used, its value no longer follows the attribute.
    const value = old instanceof HTMLInputElement ? fresh.getAttribute('value') : null;
    if (value !== null && (old as HTMLInputElement).value !== value) (old as HTMLInputElement).value = value;
  } else if (old.nodeValue !== fresh.nodeValue) old.nodeValue = fresh.nodeValue;
  const next = [...fresh.childNodes];
  [...old.childNodes].forEach((child, i) => morph(child, next[i]));
}

/** The new inside of an element. */
export function redraw(host: Element, html: string, finish: (draft: Element) => void = () => {}): void {
  const draft = host.cloneNode(false) as Element;
  draft.innerHTML = html;
  finish(draft);
  // The host itself always stays; only what is inside it may change.
  if (host.childNodes.length !== draft.childNodes.length) return host.replaceChildren(...draft.childNodes);
  const next = [...draft.childNodes];
  [...host.childNodes].forEach((child, i) => morph(child, next[i]));
}
