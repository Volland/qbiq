// Minimal syntax highlighter for Qbiq code blocks (<code class="qb">). No dependencies.
(function () {
  // Built-in grammar keywords (spec v0.3) plus the std syntax used on the page.
  var KEYWORDS = ["def", "theorem", "inductive", "effect", "instance", "import", "open", "where",
    "with", "fun", "match", "handle", "return", "resume", "let", "by", "Type", "Outer", "Eff",
    "Row", "TypeRow", "Level", "I", "syntax", "macro", "macro_rules", "elab_rules",
    "structure", "if", "then", "else", "for", "in", "do"];
  var rules = [
    ["com", /--[^\n]*/y],
    ["com", /\/-[\s\S]*?-\//y],
    ["str", /"(?:[^"\\]|\\.)*"/y],
    ["hole", /[?$][a-z_][A-Za-z0-9_']*/y],
    ["kw", new RegExp("\\b(?:" + KEYWORDS.join("|") + ")\\b", "y")],
    ["num", /\b\d+\b/y],
    ["ty", /\b[A-Z][A-Za-z0-9_]*\b/y],
  ];
  function esc(s) { return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); }
  function highlight(src) {
    var out = "", plain = "", i = 0;
    outer: while (i < src.length) {
      for (var r = 0; r < rules.length; r++) {
        var re = rules[r][1];
        re.lastIndex = i;
        var m = re.exec(src);
        if (m && m[0].length) {
          out += esc(plain); plain = "";
          out += '<span class="tk-' + rules[r][0] + '">' + esc(m[0]) + "</span>";
          i += m[0].length;
          continue outer;
        }
      }
      plain += src[i++];
    }
    return out + esc(plain);
  }
  document.querySelectorAll("code.qb").forEach(function (el) {
    el.innerHTML = highlight(el.textContent);
  });
})();
