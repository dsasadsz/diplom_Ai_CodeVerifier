// A lightweight lexical highlighter, not a parser. Source is never HTML or executable.
const keywords = {
  python: new Set("and as assert async await break class continue def del elif else except False finally for from global if import in is lambda None nonlocal not or pass raise return True try while with yield match case".split(" ")),
  javascript: new Set("async await break case catch class const continue debugger default delete do else export extends false finally for function if import in instanceof let new null of return static super switch this throw true try typeof undefined var void while with yield".split(" ")),
};

const patterns = {
  python: /(?<comment>#[^\n]*)|(?<string>"""(?:\\[\s\S]|(?!""")[^\\])*?(?:"""|$)|'''(?:\\[\s\S]|(?!''')[^\\])*?(?:'''|$)|"(?:\\[^\n]|[^"\\\n])*"?|'(?:\\[^\n]|[^'\\\n])*'?)|(?<number>\b(?:0[xX][\da-fA-F_]+|0[bB][01_]+|0[oO][0-7_]+|\d[\d_]*(?:\.[\d_]+)?(?:[eE][+-]?[\d_]+)?))|(?<word>[\p{ID_Start}_][\p{ID_Continue}_]*)/gu,
  javascript: /(?<comment>\/\/[^\n]*|\/\*[\s\S]*?(?:\*\/|$))|(?<string>`(?:\\[\s\S]|[^`\\])*`?|"(?:\\[\s\S]|[^"\\\n])*"?|'(?:\\[\s\S]|[^'\\\n])*'?)|(?<number>\b(?:0[xX][\da-fA-F_]+|0[bB][01_]+|0[oO][0-7_]+|\d[\d_]*(?:\.[\d_]+)?(?:[eE][+-]?[\d_]+)?))|(?<word>[\p{ID_Start}_$][\p{ID_Continue}_$]*)/gu,
};

export function highlight(target, source, language) {
  // Bound tokenization work for oversized model replies; leave the full text copyable.
  if (!Object.hasOwn(patterns, language) || source.length > 65536) {
    target.textContent = source;
    return;
  }
  const fragment = document.createDocumentFragment();
  let end = 0;
  for (const match of source.matchAll(patterns[language])) {
    fragment.append(source.slice(end, match.index));
    const {comment, string, number, word} = match.groups;
    const kind = comment !== undefined ? "comment" : string !== undefined ? "string" :
      number !== undefined ? "number" : keywords[language].has(word) ? "keyword" : null;
    if (kind) {
      const span = document.createElement("span");
      span.className = "token-" + kind;
      span.textContent = match[0];
      fragment.append(span);
    } else {
      fragment.append(match[0]);
    }
    end = match.index + match[0].length;
  }
  fragment.append(source.slice(end));
  target.replaceChildren(fragment);
}

export function editorHighlight(textarea, language) {
  const mirror = textarea.previousElementSibling;
  const target = mirror.querySelector("code");

  function syncScroll() {
    mirror.scrollTop = textarea.scrollTop;
    mirror.scrollLeft = textarea.scrollLeft;
  }

  function refresh() {
    highlight(target, textarea.value, language());
    // A trailing newline needs a final empty line in the mirror, like the textarea.
    if (textarea.value.endsWith("\n")) target.append("\n");
    syncScroll();
  }

  textarea.addEventListener("input", refresh);
  textarea.addEventListener("scroll", syncScroll);
  refresh();
  textarea.parentElement.classList.add("highlighted");
  return refresh;
}
