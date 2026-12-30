/*
 * The editor of the prompt (spec 003: FR-313, FR-314, research R308).
 *
 * The plain field of the form always works. This only puts EasyMDE over it, configured to make no
 * request to other addresses and to work with the keyboard. If anything fails, the field comes back.
 */
"use strict";

document.addEventListener("DOMContentLoaded", () => {
  const field = document.getElementById("id_text");
  if (!field || typeof EasyMDE === "undefined") {
    return;
  }
  try {
    createEditor(field);
  } catch (error) {
    console.error(error);
    restoreField(field);
  }

  function createEditor(element) {
    const button = (name, title, action, icon) => ({
      name,
      title,
      action,
      className: `fa ${icon}`,
    });
    const { codemirror, gui } = new EasyMDE({
      element,
      autoDownloadFontAwesome: false, // it would come from a CDN
      spellChecker: false, // idem, the dictionary; the one of the browser stays
      status: false,
      forceSync: true,
      inputStyle: "contenteditable",
      toolbar: [
        button("bold", "Negrito", EasyMDE.toggleBold, "fa-bold"),
        button("italic", "Itálico", EasyMDE.toggleItalic, "fa-italic"),
        button("heading", "Título", EasyMDE.toggleHeadingSmaller, "fa-heading"),
        button("quote", "Citação", EasyMDE.toggleBlockquote, "fa-quote-left"),
        button("unordered-list", "Lista", EasyMDE.toggleUnorderedList, "fa-list-ul"),
        button("ordered-list", "Lista numerada", EasyMDE.toggleOrderedList, "fa-list-ol"),
        button("undo", "Desfazer", EasyMDE.undo, "fa-rotate-left"),
        button("redo", "Refazer", EasyMDE.redo, "fa-rotate-right"),
      ],
      // The preview would load the images of the text from other addresses.
      shortcuts: {
        togglePreview: null,
        toggleSideBySide: null,
        toggleFullScreen: null,
        drawImage: null,
        drawLink: null,
      },
    });

    // Tab and Shift+Tab leave the field, as in any form.
    codemirror.setOption("extraKeys", {
      ...codemirror.getOption("extraKeys"),
      Tab: false,
      "Shift-Tab": false,
    });

    gui.toolbar.setAttribute("aria-label", "Formatação");
    for (const control of gui.toolbar.querySelectorAll("button")) {
      control.tabIndex = 0;
    }

    // What the field had: its role, its name, its help and its error.
    const input = codemirror.getInputField();
    input.setAttribute("role", "textbox");
    input.setAttribute("aria-multiline", "true");
    const label = document.querySelector(`label[for="${element.id}"]`);
    input.setAttribute("aria-label", label.textContent.trim().replace(/:$/, ""));
    for (const name of ["aria-describedby", "aria-invalid"]) {
      if (element.hasAttribute(name)) {
        input.setAttribute(name, element.getAttribute(name));
      }
    }
    label.addEventListener("click", () => codemirror.focus());
  }

  /** Removes whatever was created, including what would overwrite the field when it is sent. */
  function restoreField(element) {
    const { parentNode } = element;
    const wrapper = parentNode.querySelector(".CodeMirror");
    if (wrapper) {
      parentNode.append(wrapper); // CodeMirror removes it from there
      wrapper.CodeMirror.toTextArea();
    }
    parentNode.querySelector(".EasyMDEContainer")?.remove();
    element.style.display = "";
  }
});
