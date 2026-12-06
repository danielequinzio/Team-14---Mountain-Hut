// The text format of a menu, and the editing helpers behind the toolbar.
//
// The backend stores a menu as plain text (at most 2000 characters), so the
// bold, italic and lists of the menu come from this small markdown-like syntax:
//
//   **bold**              bold
//   *italic*              italic
//   - item                a list item
//     - sub-item          two spaces more = one level deeper (up to 3 levels)
//   an empty line         starts a new paragraph
//
// Nothing here produces HTML: the text is turned into plain objects, and the
// MenuText component renders them as React elements (so a menu can never inject
// markup into the page).

export const MENU_MAX_LENGTH = 2000;

const MAX_LEVEL = 2; // a list has at most 3 levels: item, sub-item, sub-sub-item
const INDENT = "  ";

function isSpace(char) {
  return char === undefined || char.trim() === "";
}

// Position of the marker that closes the text opened at `from`, or -1.
// A marker closes only right after a character that is not a space, and the text
// it wraps cannot start with a space: so "2 * 3 * 4" stays as it is.
function findClose(text, from, marker) {
  if (isSpace(text[from])) return -1;
  for (let j = from + 1; j < text.length; j += 1) {
    if (isSpace(text[j - 1])) continue;
    if (marker === "**" && text.startsWith("**", j)) {
      // in "***both***" the last two stars close the bold, the first one the italic
      return text[j + 2] === "*" ? j + 1 : j;
    }
    if (marker === "*" && text[j] === "*" && text[j + 1] !== "*" && text[j - 1] !== "*") {
      return j;
    }
  }
  return -1;
}

// "a **b** c" -> [text "a ", bold [text "b"], text " c"]. `nextKey` gives each
// part its own key for React.
export function parseInline(text, nextKey = createKeys()) {
  const parts = [];
  let buffer = "";
  let i = 0;

  function flush() {
    if (buffer) {
      parts.push({ key: nextKey(), type: "text", value: buffer });
      buffer = "";
    }
  }

  while (i < text.length) {
    let marker = null;
    if (text.startsWith("**", i)) marker = "**";
    else if (text[i] === "*") marker = "*";

    const close = marker ? findClose(text, i + marker.length, marker) : -1;
    if (close === -1) {
      buffer += text[i];
      i += 1;
    } else {
      flush();
      parts.push({
        key: nextKey(),
        type: marker === "**" ? "bold" : "italic",
        children: parseInline(text.slice(i + marker.length, close), nextKey),
      });
      i = close + marker.length;
    }
  }

  flush();
  return parts;
}

export function createKeys() {
  let count = 0;
  return () => {
    count += 1;
    return `k${count}`;
  };
}

// The flat items of a list (each with its level) as a tree: an item that is
// deeper than the one before becomes its child. A sub-item can only go one level
// deeper than the item above it.
function nestItems(flat) {
  const root = { children: [] };
  const stack = [{ level: -1, node: root }];

  for (const item of flat) {
    while (stack.length > 1 && stack[stack.length - 1].level >= item.level) stack.pop();
    const parent = stack[stack.length - 1];
    const node = { key: item.key, inline: item.inline, children: [] };
    parent.node.children.push(node);
    stack.push({ level: Math.min(item.level, parent.level + 1), node });
  }

  return root.children;
}

// The menu text as blocks: { type: "p", inline } or { type: "list", items }.
export function parseMenu(text) {
  const nextKey = createKeys();
  const blocks = [];
  let list = null;

  for (const raw of String(text ?? "").replace(/\r\n?/g, "\n").replace(/\t/g, INDENT).split("\n")) {
    const line = raw.trimStart();
    const marked = line.startsWith("- ");
    const content = marked ? line.slice(2).trim() : "";

    if (content) {
      if (!list) {
        list = { key: nextKey(), type: "list", flat: [] };
        blocks.push(list);
      }
      const level = Math.min(Math.floor((raw.length - line.length) / INDENT.length), MAX_LEVEL);
      list.flat.push({ key: nextKey(), level, inline: parseInline(content, nextKey) });
    } else if (!marked) {
      list = null;
      if (line.trim()) {
        blocks.push({ key: nextKey(), type: "p", inline: parseInline(line.trim(), nextKey) });
      }
    } // an empty "- " is ignored
  }

  return blocks.map((block) =>
    block.type === "list" ? { key: block.key, type: "list", items: nestItems(block.flat) } : block
  );
}

// The text without its formatting marks, for a one-line label.
export function plainFirstLine(text, maxLength = 70) {
  const first = String(text ?? "")
    .split("\n")
    .map((line) => line.trim())
    .find(Boolean) ?? "";
  const plain = first.replace(/^- +/, "").split("*").join("");
  return plain.length > maxLength ? `${plain.slice(0, maxLength - 1)}…` : plain;
}

// ---------------------------------------------------------------------------
// Toolbar helpers. Each one takes the text and the selection (start, end) and
// returns the new text and the new selection: { value, start, end }.
// ---------------------------------------------------------------------------

// How many "*" in a row end at position `end` of the text, or start at `start`.
function starsBefore(text, end) {
  let count = 0;
  while (count < end && text[end - count - 1] === "*") count += 1;
  return count;
}

function starsAfter(text, start) {
  let count = 0;
  while (text[start + count] === "*") count += 1;
  return count;
}

// Bold or italic. Around a word, "*" is italic, "**" is bold and "***" is both,
// so the number of stars on both sides tells what the word already has: 2 or more
// means bold, an odd number means italic. If the button's style is already there
// the marks are taken away, otherwise they are added.
// Without a selection it adds a word to replace.
export function toggleWrap(value, start, end, marker) {
  const size = marker.length;
  const before = value.slice(0, start);
  const selected = value.slice(start, end);
  const after = value.slice(end);
  const has = (stars) => (size === 2 ? stars >= 2 : stars % 2 === 1);

  // the marks are just outside the selection
  const outside = Math.min(starsBefore(value, start), starsAfter(value, end));
  if (has(outside)) {
    return {
      value: before.slice(0, -size) + selected + after.slice(size),
      start: start - size,
      end: end - size,
    };
  }

  // the marks are inside the selection (it was selected together with them)
  const inside = Math.min(starsAfter(selected, 0), starsBefore(selected, selected.length));
  if (selected.length > inside * 2 && has(inside)) {
    const inner = selected.slice(size, -size);
    return { value: before + inner + after, start, end: start + inner.length };
  }

  const text = selected || "text";
  return {
    value: before + marker + text + marker + after,
    start: start + size,
    end: start + size + text.length,
  };
}

// The lines touched by the selection: where they start and end in the text.
function lineRange(value, start, end) {
  const from = value.lastIndexOf("\n", start - 1) + 1;
  const newline = value.indexOf("\n", end);
  return { from, to: newline === -1 ? value.length : newline };
}

function changeLines(value, start, end, change) {
  const { from, to } = lineRange(value, start, end);
  const lines = value.slice(from, to).split("\n").map((line) => (line.trim() ? change(line) : line));
  const block = lines.join("\n");
  return { value: value.slice(0, from) + block + value.slice(to), start: from, end: from + block.length };
}

function itemText(line) {
  const text = line.trimStart();
  return text.startsWith("- ") ? text.slice(2) : text;
}

// "List item": makes the lines list items; if all of them already are, takes the
// list marks away.
export function toggleList(value, start, end) {
  const { from, to } = lineRange(value, start, end);
  const lines = value.slice(from, to).split("\n").filter((line) => line.trim());
  const allTopItems = lines.length > 0 && lines.every((line) => line.startsWith("- "));
  return changeLines(value, start, end, (line) => (allTopItems ? itemText(line) : `- ${itemText(line)}`));
}

// "Sub-item": puts the lines one level deeper (two more spaces), up to 3 levels.
export function indentItem(value, start, end) {
  return changeLines(value, start, end, (line) => {
    const indent = line.length - line.trimStart().length;
    return INDENT.repeat(Math.min(indent / INDENT.length + 1, MAX_LEVEL)) + `- ${itemText(line)}`;
  });
}

// ---------------------------------------------------------------------------
// What the "Menu" step of the form sends to the backend.
// ---------------------------------------------------------------------------

// `choice` is { mode: "none" | "saved" | "new", sourceMenuId, baseMenuId, text, reusable }
// (see components/SlotMenuField.jsx).
// Returns { kind: "none" }, { kind: "set", payload } or { error }.
export function menuRequest(choice) {
  if (choice.mode === "saved") {
    if (!choice.sourceMenuId) return { error: "Choose a saved menu, or select “No menu”." };
    return { kind: "set", payload: { sourceMenuId: Number(choice.sourceMenuId) } };
  }

  if (choice.mode === "new") {
    const text = choice.text.trim();
    if (!text) return { error: "Write the menu, or select “No menu”." };
    if (text.length > MENU_MAX_LENGTH) {
      return { error: `The menu is too long: at most ${MENU_MAX_LENGTH} characters.` };
    }
    return {
      kind: "set",
      payload: {
        textMenu: text,
        // a menu written starting from a saved one: the backend makes a separate copy for this slot
        sourceMenuId: choice.baseMenuId ? Number(choice.baseMenuId) : null,
        predefined: Boolean(choice.reusable),
      },
    };
  }

  return { kind: "none" };
}
