import React from "react";
import { parseMenu } from "../staff/menuFormat";
import "./Menu.css";

// Shows the text of a menu with its formatting: **bold**, *italic*, "- item" lists
// and indented "- sub-items" (see staff/menuFormat.js for the syntax).
// It renders React elements only, never raw HTML, so any text is safe to show.
// Use it wherever a menu is shown, so the formatting is the same on every page.
export default function MenuText({ text, className = "" }) {
  const blocks = parseMenu(text);
  if (blocks.length === 0) return null;

  return (
    <div className={`me-text ${className}`.trim()}>
      {blocks.map((block) =>
        block.type === "list" ? (
          <ItemList key={block.key} items={block.items} />
        ) : (
          <p key={block.key}>
            <Inline parts={block.inline} />
          </p>
        )
      )}
    </div>
  );
}

function ItemList({ items }) {
  return (
    <ul>
      {items.map((item) => (
        <li key={item.key}>
          <Inline parts={item.inline} />
          {item.children.length > 0 && <ItemList items={item.children} />}
        </li>
      ))}
    </ul>
  );
}

function Inline({ parts }) {
  return parts.map((part) => <Part key={part.key} part={part} />);
}

function Part({ part }) {
  if (part.type === "bold") {
    return (
      <strong>
        <Inline parts={part.children} />
      </strong>
    );
  }
  if (part.type === "italic") {
    return (
      <em>
        <Inline parts={part.children} />
      </em>
    );
  }
  return part.value;
}
