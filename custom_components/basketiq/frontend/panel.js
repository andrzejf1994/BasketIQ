const E = globalThis, U = E.ShadowRoot && (E.ShadyCSS === void 0 || E.ShadyCSS.nativeShadow) && "adoptedStyleSheets" in Document.prototype && "replace" in CSSStyleSheet.prototype, M = /* @__PURE__ */ Symbol(), I = /* @__PURE__ */ new WeakMap();
let X = class {
  constructor(t, e, i) {
    if (this._$cssResult$ = !0, i !== M) throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");
    this.cssText = t, this.t = e;
  }
  get styleSheet() {
    let t = this.o;
    const e = this.t;
    if (U && t === void 0) {
      const i = e !== void 0 && e.length === 1;
      i && (t = I.get(e)), t === void 0 && ((this.o = t = new CSSStyleSheet()).replaceSync(this.cssText), i && I.set(e, t));
    }
    return t;
  }
  toString() {
    return this.cssText;
  }
};
const rt = (o) => new X(typeof o == "string" ? o : o + "", void 0, M), nt = (o, ...t) => {
  const e = o.length === 1 ? o[0] : t.reduce((i, s, a) => i + ((c) => {
    if (c._$cssResult$ === !0) return c.cssText;
    if (typeof c == "number") return c;
    throw Error("Value passed to 'css' function must be a 'css' function result: " + c + ". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.");
  })(s) + o[a + 1], o[0]);
  return new X(e, o, M);
}, ot = (o, t) => {
  if (U) o.adoptedStyleSheets = t.map((e) => e instanceof CSSStyleSheet ? e : e.styleSheet);
  else for (const e of t) {
    const i = document.createElement("style"), s = E.litNonce;
    s !== void 0 && i.setAttribute("nonce", s), i.textContent = e.cssText, o.appendChild(i);
  }
}, L = U ? (o) => o : (o) => o instanceof CSSStyleSheet ? ((t) => {
  let e = "";
  for (const i of t.cssRules) e += i.cssText;
  return rt(e);
})(o) : o;
const { is: ct, defineProperty: lt, getOwnPropertyDescriptor: ut, getOwnPropertyNames: dt, getOwnPropertySymbols: ht, getPrototypeOf: pt } = Object, C = globalThis, B = C.trustedTypes, mt = B ? B.emptyScript : "", yt = C.reactiveElementPolyfillSupport, z = (o, t) => o, N = { toAttribute(o, t) {
  switch (t) {
    case Boolean:
      o = o ? mt : null;
      break;
    case Object:
    case Array:
      o = o == null ? o : JSON.stringify(o);
  }
  return o;
}, fromAttribute(o, t) {
  let e = o;
  switch (t) {
    case Boolean:
      e = o !== null;
      break;
    case Number:
      e = o === null ? null : Number(o);
      break;
    case Object:
    case Array:
      try {
        e = JSON.parse(o);
      } catch {
        e = null;
      }
  }
  return e;
} }, tt = (o, t) => !ct(o, t), F = { attribute: !0, type: String, converter: N, reflect: !1, useDefault: !1, hasChanged: tt };
Symbol.metadata ??= /* @__PURE__ */ Symbol("metadata"), C.litPropertyMetadata ??= /* @__PURE__ */ new WeakMap();
let _ = class extends HTMLElement {
  static addInitializer(t) {
    this._$Ei(), (this.l ??= []).push(t);
  }
  static get observedAttributes() {
    return this.finalize(), this._$Eh && [...this._$Eh.keys()];
  }
  static createProperty(t, e = F) {
    if (e.state && (e.attribute = !1), this._$Ei(), this.prototype.hasOwnProperty(t) && ((e = Object.create(e)).wrapped = !0), this.elementProperties.set(t, e), !e.noAccessor) {
      const i = /* @__PURE__ */ Symbol(), s = this.getPropertyDescriptor(t, i, e);
      s !== void 0 && lt(this.prototype, t, s);
    }
  }
  static getPropertyDescriptor(t, e, i) {
    const { get: s, set: a } = ut(this.prototype, t) ?? { get() {
      return this[e];
    }, set(c) {
      this[e] = c;
    } };
    return { get: s, set(c) {
      const l = s?.call(this);
      a?.call(this, c), this.requestUpdate(t, l, i);
    }, configurable: !0, enumerable: !0 };
  }
  static getPropertyOptions(t) {
    return this.elementProperties.get(t) ?? F;
  }
  static _$Ei() {
    if (this.hasOwnProperty(z("elementProperties"))) return;
    const t = pt(this);
    t.finalize(), t.l !== void 0 && (this.l = [...t.l]), this.elementProperties = new Map(t.elementProperties);
  }
  static finalize() {
    if (this.hasOwnProperty(z("finalized"))) return;
    if (this.finalized = !0, this._$Ei(), this.hasOwnProperty(z("properties"))) {
      const e = this.properties, i = [...dt(e), ...ht(e)];
      for (const s of i) this.createProperty(s, e[s]);
    }
    const t = this[Symbol.metadata];
    if (t !== null) {
      const e = litPropertyMetadata.get(t);
      if (e !== void 0) for (const [i, s] of e) this.elementProperties.set(i, s);
    }
    this._$Eh = /* @__PURE__ */ new Map();
    for (const [e, i] of this.elementProperties) {
      const s = this._$Eu(e, i);
      s !== void 0 && this._$Eh.set(s, e);
    }
    this.elementStyles = this.finalizeStyles(this.styles);
  }
  static finalizeStyles(t) {
    const e = [];
    if (Array.isArray(t)) {
      const i = new Set(t.flat(1 / 0).reverse());
      for (const s of i) e.unshift(L(s));
    } else t !== void 0 && e.push(L(t));
    return e;
  }
  static _$Eu(t, e) {
    const i = e.attribute;
    return i === !1 ? void 0 : typeof i == "string" ? i : typeof t == "string" ? t.toLowerCase() : void 0;
  }
  constructor() {
    super(), this._$Ep = void 0, this.isUpdatePending = !1, this.hasUpdated = !1, this._$Em = null, this._$Ev();
  }
  _$Ev() {
    this._$ES = new Promise((t) => this.enableUpdating = t), this._$AL = /* @__PURE__ */ new Map(), this._$E_(), this.requestUpdate(), this.constructor.l?.forEach((t) => t(this));
  }
  addController(t) {
    (this._$EO ??= /* @__PURE__ */ new Set()).add(t), this.renderRoot !== void 0 && this.isConnected && t.hostConnected?.();
  }
  removeController(t) {
    this._$EO?.delete(t);
  }
  _$E_() {
    const t = /* @__PURE__ */ new Map(), e = this.constructor.elementProperties;
    for (const i of e.keys()) this.hasOwnProperty(i) && (t.set(i, this[i]), delete this[i]);
    t.size > 0 && (this._$Ep = t);
  }
  createRenderRoot() {
    const t = this.shadowRoot ?? this.attachShadow(this.constructor.shadowRootOptions);
    return ot(t, this.constructor.elementStyles), t;
  }
  connectedCallback() {
    this.renderRoot ??= this.createRenderRoot(), this.enableUpdating(!0), this._$EO?.forEach((t) => t.hostConnected?.());
  }
  enableUpdating(t) {
  }
  disconnectedCallback() {
    this._$EO?.forEach((t) => t.hostDisconnected?.());
  }
  attributeChangedCallback(t, e, i) {
    this._$AK(t, i);
  }
  _$ET(t, e) {
    const i = this.constructor.elementProperties.get(t), s = this.constructor._$Eu(t, i);
    if (s !== void 0 && i.reflect === !0) {
      const a = (i.converter?.toAttribute !== void 0 ? i.converter : N).toAttribute(e, i.type);
      this._$Em = t, a == null ? this.removeAttribute(s) : this.setAttribute(s, a), this._$Em = null;
    }
  }
  _$AK(t, e) {
    const i = this.constructor, s = i._$Eh.get(t);
    if (s !== void 0 && this._$Em !== s) {
      const a = i.getPropertyOptions(s), c = typeof a.converter == "function" ? { fromAttribute: a.converter } : a.converter?.fromAttribute !== void 0 ? a.converter : N;
      this._$Em = s;
      const l = c.fromAttribute(e, a.type);
      this[s] = l ?? this._$Ej?.get(s) ?? l, this._$Em = null;
    }
  }
  requestUpdate(t, e, i, s = !1, a) {
    if (t !== void 0) {
      const c = this.constructor;
      if (s === !1 && (a = this[t]), i ??= c.getPropertyOptions(t), !((i.hasChanged ?? tt)(a, e) || i.useDefault && i.reflect && a === this._$Ej?.get(t) && !this.hasAttribute(c._$Eu(t, i)))) return;
      this.C(t, e, i);
    }
    this.isUpdatePending === !1 && (this._$ES = this._$EP());
  }
  C(t, e, { useDefault: i, reflect: s, wrapped: a }, c) {
    i && !(this._$Ej ??= /* @__PURE__ */ new Map()).has(t) && (this._$Ej.set(t, c ?? e ?? this[t]), a !== !0 || c !== void 0) || (this._$AL.has(t) || (this.hasUpdated || i || (e = void 0), this._$AL.set(t, e)), s === !0 && this._$Em !== t && (this._$Eq ??= /* @__PURE__ */ new Set()).add(t));
  }
  async _$EP() {
    this.isUpdatePending = !0;
    try {
      await this._$ES;
    } catch (e) {
      Promise.reject(e);
    }
    const t = this.scheduleUpdate();
    return t != null && await t, !this.isUpdatePending;
  }
  scheduleUpdate() {
    return this.performUpdate();
  }
  performUpdate() {
    if (!this.isUpdatePending) return;
    if (!this.hasUpdated) {
      if (this.renderRoot ??= this.createRenderRoot(), this._$Ep) {
        for (const [s, a] of this._$Ep) this[s] = a;
        this._$Ep = void 0;
      }
      const i = this.constructor.elementProperties;
      if (i.size > 0) for (const [s, a] of i) {
        const { wrapped: c } = a, l = this[s];
        c !== !0 || this._$AL.has(s) || l === void 0 || this.C(s, void 0, a, l);
      }
    }
    let t = !1;
    const e = this._$AL;
    try {
      t = this.shouldUpdate(e), t ? (this.willUpdate(e), this._$EO?.forEach((i) => i.hostUpdate?.()), this.update(e)) : this._$EM();
    } catch (i) {
      throw t = !1, this._$EM(), i;
    }
    t && this._$AE(e);
  }
  willUpdate(t) {
  }
  _$AE(t) {
    this._$EO?.forEach((e) => e.hostUpdated?.()), this.hasUpdated || (this.hasUpdated = !0, this.firstUpdated(t)), this.updated(t);
  }
  _$EM() {
    this._$AL = /* @__PURE__ */ new Map(), this.isUpdatePending = !1;
  }
  get updateComplete() {
    return this.getUpdateComplete();
  }
  getUpdateComplete() {
    return this._$ES;
  }
  shouldUpdate(t) {
    return !0;
  }
  update(t) {
    this._$Eq &&= this._$Eq.forEach((e) => this._$ET(e, this[e])), this._$EM();
  }
  updated(t) {
  }
  firstUpdated(t) {
  }
};
_.elementStyles = [], _.shadowRootOptions = { mode: "open" }, _[z("elementProperties")] = /* @__PURE__ */ new Map(), _[z("finalized")] = /* @__PURE__ */ new Map(), yt?.({ ReactiveElement: _ }), (C.reactiveElementVersions ??= []).push("2.1.2");
const T = globalThis, Z = (o) => o, R = T.trustedTypes, K = R ? R.createPolicy("lit-html", { createHTML: (o) => o }) : void 0, et = "$lit$", f = `lit$${Math.random().toFixed(9).slice(2)}$`, it = "?" + f, ft = `<${it}>`, b = document, x = () => b.createComment(""), A = (o) => o === null || typeof o != "object" && typeof o != "function", W = Array.isArray, gt = (o) => W(o) || typeof o?.[Symbol.iterator] == "function", D = `[ 	
\f\r]`, k = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, Q = /-->/g, V = />/g, g = RegExp(`>|${D}(?:([^\\s"'>=/]+)(${D}*=${D}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`, "g"), J = /'/g, G = /"/g, st = /^(?:script|style|textarea|title)$/i, $t = (o) => (t, ...e) => ({ _$litType$: o, strings: t, values: e }), r = $t(1), v = /* @__PURE__ */ Symbol.for("lit-noChange"), n = /* @__PURE__ */ Symbol.for("lit-nothing"), Y = /* @__PURE__ */ new WeakMap(), $ = b.createTreeWalker(b, 129);
function at(o, t) {
  if (!W(o) || !o.hasOwnProperty("raw")) throw Error("invalid template strings array");
  return K !== void 0 ? K.createHTML(t) : t;
}
const bt = (o, t) => {
  const e = o.length - 1, i = [];
  let s, a = t === 2 ? "<svg>" : t === 3 ? "<math>" : "", c = k;
  for (let l = 0; l < e; l++) {
    const u = o[l];
    let d, p, h = -1, m = 0;
    for (; m < u.length && (c.lastIndex = m, p = c.exec(u), p !== null); ) m = c.lastIndex, c === k ? p[1] === "!--" ? c = Q : p[1] !== void 0 ? c = V : p[2] !== void 0 ? (st.test(p[2]) && (s = RegExp("</" + p[2], "g")), c = g) : p[3] !== void 0 && (c = g) : c === g ? p[0] === ">" ? (c = s ?? k, h = -1) : p[1] === void 0 ? h = -2 : (h = c.lastIndex - p[2].length, d = p[1], c = p[3] === void 0 ? g : p[3] === '"' ? G : J) : c === G || c === J ? c = g : c === Q || c === V ? c = k : (c = g, s = void 0);
    const y = c === g && o[l + 1].startsWith("/>") ? " " : "";
    a += c === k ? u + ft : h >= 0 ? (i.push(d), u.slice(0, h) + et + u.slice(h) + f + y) : u + f + (h === -2 ? l : y);
  }
  return [at(o, a + (o[e] || "<?>") + (t === 2 ? "</svg>" : t === 3 ? "</math>" : "")), i];
};
class P {
  constructor({ strings: t, _$litType$: e }, i) {
    let s;
    this.parts = [];
    let a = 0, c = 0;
    const l = t.length - 1, u = this.parts, [d, p] = bt(t, e);
    if (this.el = P.createElement(d, i), $.currentNode = this.el.content, e === 2 || e === 3) {
      const h = this.el.content.firstChild;
      h.replaceWith(...h.childNodes);
    }
    for (; (s = $.nextNode()) !== null && u.length < l; ) {
      if (s.nodeType === 1) {
        if (s.hasAttributes()) for (const h of s.getAttributeNames()) if (h.endsWith(et)) {
          const m = p[c++], y = s.getAttribute(h).split(f), j = /([.?@])?(.*)/.exec(m);
          u.push({ type: 1, index: a, name: j[2], strings: y, ctor: j[1] === "." ? vt : j[1] === "?" ? wt : j[1] === "@" ? kt : O }), s.removeAttribute(h);
        } else h.startsWith(f) && (u.push({ type: 6, index: a }), s.removeAttribute(h));
        if (st.test(s.tagName)) {
          const h = s.textContent.split(f), m = h.length - 1;
          if (m > 0) {
            s.textContent = R ? R.emptyScript : "";
            for (let y = 0; y < m; y++) s.append(h[y], x()), $.nextNode(), u.push({ type: 2, index: ++a });
            s.append(h[m], x());
          }
        }
      } else if (s.nodeType === 8) if (s.data === it) u.push({ type: 2, index: a });
      else {
        let h = -1;
        for (; (h = s.data.indexOf(f, h + 1)) !== -1; ) u.push({ type: 7, index: a }), h += f.length - 1;
      }
      a++;
    }
  }
  static createElement(t, e) {
    const i = b.createElement("template");
    return i.innerHTML = t, i;
  }
}
function w(o, t, e = o, i) {
  if (t === v) return t;
  let s = i !== void 0 ? e._$Co?.[i] : e._$Cl;
  const a = A(t) ? void 0 : t._$litDirective$;
  return s?.constructor !== a && (s?._$AO?.(!1), a === void 0 ? s = void 0 : (s = new a(o), s._$AT(o, e, i)), i !== void 0 ? (e._$Co ??= [])[i] = s : e._$Cl = s), s !== void 0 && (t = w(o, s._$AS(o, t.values), s, i)), t;
}
class _t {
  constructor(t, e) {
    this._$AV = [], this._$AN = void 0, this._$AD = t, this._$AM = e;
  }
  get parentNode() {
    return this._$AM.parentNode;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  u(t) {
    const { el: { content: e }, parts: i } = this._$AD, s = (t?.creationScope ?? b).importNode(e, !0);
    $.currentNode = s;
    let a = $.nextNode(), c = 0, l = 0, u = i[0];
    for (; u !== void 0; ) {
      if (c === u.index) {
        let d;
        u.type === 2 ? d = new q(a, a.nextSibling, this, t) : u.type === 1 ? d = new u.ctor(a, u.name, u.strings, this, t) : u.type === 6 && (d = new zt(a, this, t)), this._$AV.push(d), u = i[++l];
      }
      c !== u?.index && (a = $.nextNode(), c++);
    }
    return $.currentNode = b, s;
  }
  p(t) {
    let e = 0;
    for (const i of this._$AV) i !== void 0 && (i.strings !== void 0 ? (i._$AI(t, i, e), e += i.strings.length - 2) : i._$AI(t[e])), e++;
  }
}
class q {
  get _$AU() {
    return this._$AM?._$AU ?? this._$Cv;
  }
  constructor(t, e, i, s) {
    this.type = 2, this._$AH = n, this._$AN = void 0, this._$AA = t, this._$AB = e, this._$AM = i, this.options = s, this._$Cv = s?.isConnected ?? !0;
  }
  get parentNode() {
    let t = this._$AA.parentNode;
    const e = this._$AM;
    return e !== void 0 && t?.nodeType === 11 && (t = e.parentNode), t;
  }
  get startNode() {
    return this._$AA;
  }
  get endNode() {
    return this._$AB;
  }
  _$AI(t, e = this) {
    t = w(this, t, e), A(t) ? t === n || t == null || t === "" ? (this._$AH !== n && this._$AR(), this._$AH = n) : t !== this._$AH && t !== v && this._(t) : t._$litType$ !== void 0 ? this.$(t) : t.nodeType !== void 0 ? this.T(t) : gt(t) ? this.k(t) : this._(t);
  }
  O(t) {
    return this._$AA.parentNode.insertBefore(t, this._$AB);
  }
  T(t) {
    this._$AH !== t && (this._$AR(), this._$AH = this.O(t));
  }
  _(t) {
    this._$AH !== n && A(this._$AH) ? this._$AA.nextSibling.data = t : this.T(b.createTextNode(t)), this._$AH = t;
  }
  $(t) {
    const { values: e, _$litType$: i } = t, s = typeof i == "number" ? this._$AC(t) : (i.el === void 0 && (i.el = P.createElement(at(i.h, i.h[0]), this.options)), i);
    if (this._$AH?._$AD === s) this._$AH.p(e);
    else {
      const a = new _t(s, this), c = a.u(this.options);
      a.p(e), this.T(c), this._$AH = a;
    }
  }
  _$AC(t) {
    let e = Y.get(t.strings);
    return e === void 0 && Y.set(t.strings, e = new P(t)), e;
  }
  k(t) {
    W(this._$AH) || (this._$AH = [], this._$AR());
    const e = this._$AH;
    let i, s = 0;
    for (const a of t) s === e.length ? e.push(i = new q(this.O(x()), this.O(x()), this, this.options)) : i = e[s], i._$AI(a), s++;
    s < e.length && (this._$AR(i && i._$AB.nextSibling, s), e.length = s);
  }
  _$AR(t = this._$AA.nextSibling, e) {
    for (this._$AP?.(!1, !0, e); t !== this._$AB; ) {
      const i = Z(t).nextSibling;
      Z(t).remove(), t = i;
    }
  }
  setConnected(t) {
    this._$AM === void 0 && (this._$Cv = t, this._$AP?.(t));
  }
}
class O {
  get tagName() {
    return this.element.tagName;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  constructor(t, e, i, s, a) {
    this.type = 1, this._$AH = n, this._$AN = void 0, this.element = t, this.name = e, this._$AM = s, this.options = a, i.length > 2 || i[0] !== "" || i[1] !== "" ? (this._$AH = Array(i.length - 1).fill(new String()), this.strings = i) : this._$AH = n;
  }
  _$AI(t, e = this, i, s) {
    const a = this.strings;
    let c = !1;
    if (a === void 0) t = w(this, t, e, 0), c = !A(t) || t !== this._$AH && t !== v, c && (this._$AH = t);
    else {
      const l = t;
      let u, d;
      for (t = a[0], u = 0; u < a.length - 1; u++) d = w(this, l[i + u], e, u), d === v && (d = this._$AH[u]), c ||= !A(d) || d !== this._$AH[u], d === n ? t = n : t !== n && (t += (d ?? "") + a[u + 1]), this._$AH[u] = d;
    }
    c && !s && this.j(t);
  }
  j(t) {
    t === n ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, t ?? "");
  }
}
class vt extends O {
  constructor() {
    super(...arguments), this.type = 3;
  }
  j(t) {
    this.element[this.name] = t === n ? void 0 : t;
  }
}
class wt extends O {
  constructor() {
    super(...arguments), this.type = 4;
  }
  j(t) {
    this.element.toggleAttribute(this.name, !!t && t !== n);
  }
}
class kt extends O {
  constructor(t, e, i, s, a) {
    super(t, e, i, s, a), this.type = 5;
  }
  _$AI(t, e = this) {
    if ((t = w(this, t, e, 0) ?? n) === v) return;
    const i = this._$AH, s = t === n && i !== n || t.capture !== i.capture || t.once !== i.once || t.passive !== i.passive, a = t !== n && (i === n || s);
    s && this.element.removeEventListener(this.name, this, i), a && this.element.addEventListener(this.name, this, t), this._$AH = t;
  }
  handleEvent(t) {
    typeof this._$AH == "function" ? this._$AH.call(this.options?.host ?? this.element, t) : this._$AH.handleEvent(t);
  }
}
class zt {
  constructor(t, e, i) {
    this.element = t, this.type = 6, this._$AN = void 0, this._$AM = e, this.options = i;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  _$AI(t) {
    w(this, t);
  }
}
const St = T.litHtmlPolyfillSupport;
St?.(P, q), (T.litHtmlVersions ??= []).push("3.3.3");
const xt = (o, t, e) => {
  const i = e?.renderBefore ?? t;
  let s = i._$litPart$;
  if (s === void 0) {
    const a = e?.renderBefore ?? null;
    i._$litPart$ = s = new q(t.insertBefore(x(), a), a, void 0, e ?? {});
  }
  return s._$AI(o), s;
};
const H = globalThis;
class S extends _ {
  constructor() {
    super(...arguments), this.renderOptions = { host: this }, this._$Do = void 0;
  }
  createRenderRoot() {
    const t = super.createRenderRoot();
    return this.renderOptions.renderBefore ??= t.firstChild, t;
  }
  update(t) {
    const e = this.render();
    this.hasUpdated || (this.renderOptions.isConnected = this.isConnected), super.update(t), this._$Do = xt(e, this.renderRoot, this.renderOptions);
  }
  connectedCallback() {
    super.connectedCallback(), this._$Do?.setConnected(!0);
  }
  disconnectedCallback() {
    super.disconnectedCallback(), this._$Do?.setConnected(!1);
  }
  render() {
    return v;
  }
}
S._$litElement$ = !0, S.finalized = !0, H.litElementHydrateSupport?.({ LitElement: S });
const At = H.litElementPolyfillSupport;
At?.({ LitElement: S });
(H.litElementVersions ??= []).push("4.2.2");
const Pt = [
  "overview",
  "receipts",
  "products",
  "mapping",
  "categories",
  "coupons",
  "prices",
  "budgets",
  "analytics",
  "predictions",
  "suggestions",
  "loyalty",
  "settings",
  "diagnostics"
], qt = {
  product_search: ["Search retailer products", "Szukaj produktów sieci"],
  split_history: ["Split history", "Historia podziałów"],
  mapped_expenditure: ["Moved line expenditure", "Wydatki z przeniesionych pozycji"],
  lines_moved: ["Moved receipt lines", "Przeniesione pozycje"],
  undone: ["Undone", "Cofnięto"],
  original_pdf: ["Original PDF", "Oryginalny PDF"],
  download_pdf: ["Download original PDF", "Pobierz oryginalny PDF"],
  render_pdf: ["View PDF page", "Wyświetl stronę PDF"],
  page_number: ["Page number", "Numer strony"],
  shrinkflation: ["Package-size evidence", "Dane o wielkości opakowania"],
  before: ["Earlier observation", "Wcześniejsza obserwacja"],
  after: ["Later observation", "Późniejsza obserwacja"],
  old_size: ["Earlier package size", "Wcześniejszy rozmiar opakowania"],
  new_size: ["Later package size", "Późniejszy rozmiar opakowania"],
  old_price: ["Earlier unit price", "Wcześniejsza cena jednostkowa"],
  new_price: ["Later unit price", "Późniejsza cena jednostkowa"],
  confirmed_reduction: ["Confirmed size reduction", "Potwierdzone zmniejszenie opakowania"],
  suspected_shrinkflation: ["Suspected shrinkflation", "Podejrzenie downsizingu"],
  insufficient_evidence: ["Insufficient package evidence", "Za mało danych o opakowaniu"],
  confirm_package: ["Review package evidence", "Sprawdź dane o opakowaniu"],
  confirm_replacement: ["Confirm that the smaller package replaced the larger one", "Potwierdź, że mniejsze opakowanie zastąpiło większe"],
  queue_ai: ["Queue selected items for AI classification", "Dodaj zaznaczone pozycje do kolejki klasyfikacji AI"],
  ai_queue: ["AI classification queue", "Kolejka klasyfikacji AI"],
  batch_size: ["Items per request", "Pozycje w żądaniu"],
  entity: ["Entity", "Encja"],
  sort: ["Sort", "Sortowanie"],
  store: ["Store", "Sklep"],
  id: ["ID", "Identyfikator"],
  piece: ["Pieces", "Sztuki"],
  ai_progress: ["Classification progress", "Postęp klasyfikacji"],
  write_status: ["List write status", "Stan zapisu na liście"],
  attempted: ["Awaiting confirmation", "Oczekuje na potwierdzenie"],
  linked: ["Linked", "Powiązano"],
  completed: ["Completed", "Ukończono"],
  unsupported: ["Unsupported", "Nieobsługiwane"],
  closed: ["Closed", "Zamknięte"],
  queued: ["Queued", "W kolejce"],
  running: ["Running", "W toku"],
  done: ["Done", "Gotowe"],
  cancelled: ["Cancelled", "Anulowano"],
  attempts: ["Attempts", "Próby"],
  retry_ai: ["Retry classification", "Ponów klasyfikację"],
  price_increase: ["Significant price increase", "Znaczący wzrost ceny"],
  price_decrease: ["Significant price decrease", "Znaczący spadek ceny"],
  unusual_spending: ["Unusual spending", "Nietypowy wydatek"],
  premature_repeat: ["Early repeat purchase", "Przedwczesny ponowny zakup"],
  replenishment: ["Predicted replenishment", "Prognozowana potrzeba uzupełnienia"],
  price_threshold: ["Price change threshold (%)", "Próg zmiany ceny (%)"],
  spending_threshold: ["Spending above the usual receipt (%)", "Wydatek ponad typowy paragon (%)"],
  repeat_days: ["Repeat purchase lead time (days)", "Wyprzedzenie ponownego zakupu (dni)"],
  coupon_days: ["Coupon expiry lead time (days)", "Wyprzedzenie terminu wygaśnięcia kuponu (dni)"],
  grouped: ["Hourly digest", "Podsumowanie godzinowe"],
  recipients: ["Recipients", "Odbiorcy"],
  notify_scripts: ["Home Assistant notification scripts", "Skrypty powiadomień Home Assistant"],
  split_product: ["Split a product", "Rozdziel produkt"],
  split_items: ["Load assigned receipt lines", "Wczytaj przypisane pozycje"],
  future_matches: ["Move all past and future matches for the selected retailer codes", "Przenieś wszystkie wcześniejsze i przyszłe dopasowania dla wybranych kodów sieci"],
  undo_split: ["Undo split", "Cofnij podział"],
  similarity: ["Rank mapping suggestions", "Uszereguj sugestie mapowania"],
  reasons: ["Evidence", "Przesłanki"],
  score: ["Score", "Wynik"],
  name_match: ["Similar name", "Podobna nazwa"],
  verified_identifier: ["Verified identifier", "Zweryfikowany identyfikator"],
  retailer_code: ["Retailer code", "Kod sieci"],
  brand_match: ["Matching brand", "Zgodna marka"],
  package_match: ["Matching package", "Zgodne opakowanie"],
  package_differs: ["Different package", "Inne opakowanie"],
  unit_match: ["Matching unit", "Zgodna jednostka"],
  approved_mapping: ["Approved mapping", "Zatwierdzone mapowanie"],
  reconstructed: ["Reconstructed receipt from structured data", "Paragon odtworzony z danych strukturalnych"],
  document_layout: ["Original receipt layout with unsafe content removed", "Układ oryginału po usunięciu niebezpiecznej zawartości"],
  download_safe: ["Download sanitized HTML", "Pobierz oczyszczony HTML"],
  current_price: ["Current retailer price", "Aktualna cena w sieci"],
  observed: ["Observed at", "Zaobserwowano"],
  regular: ["Regular price", "Cena regularna"],
  promotional: ["Promotional price", "Cena promocyjna"],
  ean: ["Barcode", "Kod kreskowy"],
  todo_destination: ["To-do destination", "Docelowa lista zadań"],
  owned: ["BasketIQ list", "Lista BasketIQ"],
  todo_provider_limit: ["External lists require descriptions and stable item IDs. Unconfirmed writes are never repeated automatically.", "Listy zewnętrzne wymagają opisów i stałych identyfikatorów. Niezatwierdzony zapis nie jest automatycznie ponawiany."],
  seasonal_years: ["Seasonal evidence years", "Lata danych sezonowych"],
  overview: ["Overview", "Przegląd"],
  receipts: ["Receipts", "Paragony"],
  products: ["Products", "Produkty"],
  mapping: ["Mapping", "Mapowanie"],
  categories: ["Categories", "Kategorie"],
  coupons: ["Coupons", "Kupony"],
  prices: ["Prices", "Ceny"],
  budgets: ["Budgets", "Budżety"],
  analytics: ["Analytics", "Analizy"],
  predictions: ["Purchase predictions", "Prognozy zakupów"],
  suggestions: ["Shopping list", "Lista zakupów"],
  loyalty: ["Loyalty cards", "Karty lojalnościowe"],
  settings: ["Settings", "Ustawienia"],
  diagnostics: ["Diagnostics", "Diagnostyka"],
  refresh: ["Refresh", "Odśwież"],
  loading: ["Loading…", "Ładowanie…"],
  empty: ["No results", "Brak wyników"],
  failed: ["Operation failed. Check the inputs and try again.", "Operacja nie powiodła się. Sprawdź dane i spróbuj ponownie."],
  account: ["Account", "Konto"],
  retailer: ["Retailer", "Sieć"],
  category: ["Category", "Kategoria"],
  equivalent: ["Purchasing group", "Grupa zakupowa"],
  member: ["Household member", "Domownik"],
  date: ["Date", "Data"],
  start: ["From", "Od"],
  end: ["Through", "Do"],
  search: ["Search item names", "Szukaj nazw produktów"],
  total: ["Paid amount", "Kwota zapłacona"],
  currency: ["Currency", "Waluta"],
  minimum: ["Minimum (minor units)", "Minimum (gr)"],
  maximum: ["Maximum (minor units)", "Maksimum (gr)"],
  name: ["Name", "Nazwa"],
  quantity: ["Quantity", "Ilość"],
  price: ["Price", "Cena"],
  unit: ["Unit", "Jednostka"],
  refund: ["Refund", "Zwrot"],
  complete: ["Complete", "Kompletny"],
  incomplete: ["Incomplete", "Niekompletny"],
  title: ["Title", "Tytuł"],
  status: ["Status", "Status"],
  available: ["Available", "Dostępny"],
  active: ["Activated", "Aktywowany"],
  expired: ["Expired", "Wygasły"],
  pending: ["Pending", "Oczekujące"],
  added: ["Added", "Dodane"],
  rejected: ["Rejected", "Odrzucone"],
  accepted: ["Accepted", "Zaakceptowane"],
  snoozed: ["Snoozed", "Odłożone"],
  purchased: ["Purchased", "Kupione"],
  insufficient_data: ["Insufficient data", "Za mało danych"],
  not_due: ["Not due", "Jeszcze za wcześnie"],
  due_soon: ["Due soon", "Wkrótce"],
  due: ["Due", "Termin zakupu"],
  overdue: ["Overdue", "Po terminie"],
  uncertain: ["Uncertain", "Niepewne"],
  previous: ["Previous", "Poprzednia"],
  next: ["Next", "Następna"],
  effect: ["Action", "Działanie"],
  inspect: ["Inspect", "Sprawdź"],
  remove: ["Remove", "Usuń"],
  close: ["Close", "Zamknij"],
  any: ["All", "Wszystkie"],
  save: ["Save", "Zapisz"],
  create: ["Create", "Utwórz"],
  parent: ["Parent category", "Kategoria nadrzędna"],
  kind: ["Type", "Typ"],
  archived: ["Archived", "Zarchiwizowana"],
  group: ["Group", "Grupa"],
  product: ["Canonical product", "Produkt kanoniczny"],
  scope: ["Scope", "Zakres"],
  target: ["Target ID", "Identyfikator celu"],
  purpose: ["Purpose", "Cel"],
  enabled: ["Included", "Uwzględnij"],
  excluded: ["Excluded", "Wyklucz"],
  inherit: ["Inherit", "Dziedzicz"],
  assignments: ["Approve mapping", "Zatwierdź mapowanie"],
  item: ["Receipt item", "Pozycja paragonu"],
  receipt: ["Receipt", "Paragon"],
  retailer_product: ["Retailer product", "Produkt sieci"],
  balance: ["Balance", "Saldo"],
  card: ["Card", "Karta"],
  newest: ["Newest first", "Od najnowszych"],
  oldest: ["Oldest first", "Od najstarszych"],
  highest: ["Highest amount", "Najwyższa kwota"],
  retry: ["Retry incomplete receipt", "Ponów pobieranie paragonu"],
  unknown: ["Unknown", "Nieznane"],
  average_basket: ["Average basket", "Średnia wartość koszyka"],
  median_basket: ["Median basket", "Mediana wartości koszyka"],
  actual_paid: ["Actual paid", "Zapłacono"],
  known_savings: ["Known savings", "Znane oszczędności"],
  product_expenditure: ["Product expenditure", "Wydatki na produkty"],
  analyzed_expenditure: ["Analyzed expenditure", "Analizowane wydatki"],
  excluded_expenditure: ["Excluded expenditure", "Wyłączone wydatki"],
  returns: ["Returns", "Zwroty"],
  unknown_lines: ["Lines with unknown amounts", "Pozycje bez kwoty"],
  amount: ["Amount", "Kwota"],
  last_observed: ["Last observed", "Ostatnia obserwacja"],
  last: ["Last", "Ostatnia"],
  min: ["Minimum", "Minimum"],
  max: ["Maximum", "Maksimum"],
  median: ["Median", "Mediana"],
  average: ["Average", "Średnia"],
  observations: ["Observations", "Obserwacje"],
  household: ["Household", "Gospodarstwo domowe"],
  period: ["Override month", "Miesiąc wyjątku"],
  amount_minor: ["Limit (minor units)", "Limit (gr)"],
  threshold: ["Threshold (%)", "Próg (%)"],
  actual: ["Product spending", "Wydatki na produkty"],
  remaining: ["Remaining", "Pozostało"],
  utilized_percent: ["Used (%)", "Wykorzystano (%)"],
  forecast: ["Month-end estimate", "Prognoza na koniec miesiąca"],
  daily_allowance: ["Daily allowance", "Limit dzienny"],
  expected_overspending: ["Expected overrun", "Prognozowane przekroczenie"],
  last_purchase: ["Last purchase", "Ostatni zakup"],
  last_quantity: ["Last quantity", "Ostatnia ilość"],
  next_purchase: ["Predicted date", "Prognozowana data"],
  predicted: ["Predicted date", "Prognozowana data"],
  suggested_quantity: ["Suggested quantity", "Sugerowana ilość"],
  confidence: ["Confidence score", "Wskaźnik pewności"],
  purchase_days: ["Purchase days", "Dni zakupów"],
  typical_interval_days: ["Typical interval (days)", "Typowy odstęp (dni)"],
  daily_consumption_estimate: ["Estimated daily consumption", "Szacowane dzienne zużycie"],
  stock_override: ["Stock correction", "Korekta zapasu"],
  interval: ["Override interval (days)", "Ręczny odstęp (dni)"],
  model: [
    "The estimate scales the median purchase interval by the size of the last purchase. It requires three purchase days and does not measure stock.",
    "Prognoza skaluje medianę odstępu między zakupami według ilości z ostatniego zakupu. Wymaga trzech dni zakupów i nie mierzy zapasów."
  ],
  generate: ["Generate suggestions", "Utwórz sugestie"],
  add: ["Add to BasketIQ To-do", "Dodaj do listy BasketIQ"],
  reject: ["Reject", "Odrzuć"],
  success: ["Last successful sync", "Ostatnia udana synchronizacja"],
  problem: ["Sync problem", "Problem synchronizacji"],
  export: ["Export data to Home Assistant config", "Eksportuj dane do konfiguracji Home Assistant"],
  history: ["Mapping history", "Historia mapowań"],
  previous_mapping: ["Previous product", "Poprzedni produkt"],
  current: ["Current product", "Aktualny produkt"],
  stamp: ["Changed", "Zmieniono"],
  spending: ["Spending statistics", "Statystyki wydatków"],
  frequency: ["Purchase frequency", "Częstotliwość zakupów"],
  inventory: ["Stock estimates", "Szacowanie zapasów"],
  todo: ["Automatic To-do", "Automatyczna lista zakupów"],
  index: ["Price index", "Indeks cen"],
  notifications: ["Notifications", "Powiadomienia"],
  restricted: ["Warn after restricted purchase", "Ostrzegaj po ograniczonym zakupie"],
  ai: ["AI analysis", "Analiza AI"],
  canonical_name: ["Canonical name", "Nazwa kanoniczna"],
  occurrences: ["Occurrences", "Wystąpienia"],
  adjustments: ["Adjustments", "Korekty"],
  lines: ["Receipt lines", "Pozycje paragonu"],
  known_totals: ["Known totals", "Znane sumy"],
  yes: ["Yes", "Tak"],
  no: ["No", "Nie"],
  selected: ["Selected", "Zaznaczono"],
  edit: ["Edit", "Edytuj"],
  week: ["This week", "Ten tydzień"],
  month: ["This month", "Ten miesiąc"],
  ai_analysis: ["Explain this period with AI Task", "Wyjaśnij okres za pomocą AI Task"],
  ai_analysis_notice: [
    "The selected provider receives aggregate spending and budget figures.",
    "Wybrany dostawca otrzymuje zagregowane dane o wydatkach i budżetach."
  ],
  receipt_image: ["Recognize receipt image", "Rozpoznaj zdjęcie paragonu"],
  image_notice: [
    "Choose a local Home Assistant media image. The selected AI provider receives the image. Review the extracted receipt before importing.",
    "Wybierz lokalny obraz z mediów Home Assistant. Wybrany dostawca AI otrzyma obraz. Sprawdź odczytany paragon przed importem."
  ],
  review_receipt: ["Review extracted receipt", "Sprawdź odczytany paragon"],
  correct_draft: ["Correct the draft before importing.", "Popraw dane przed importem."],
  cancel_ai: ["Cancel AI request", "Anuluj żądanie AI"],
  cooldown: ["Cooldown (minutes)", "Przerwa (minuty)"],
  quiet_start: ["Quiet hours start", "Początek ciszy"],
  quiet_end: ["Quiet hours end", "Koniec ciszy"],
  snooze_until: ["Snooze through", "Wstrzymaj do"],
  notify_entity: ["Notification recipient", "Odbiorca powiadomień"],
  budget_threshold: ["Budget threshold", "Próg budżetu"],
  budget_exceeded: ["Budget exceeded", "Przekroczenie budżetu"],
  predicted_overspending: ["Expected budget overrun", "Prognozowane przekroczenie budżetu"],
  unmapped_product: ["Unmapped product", "Niezmapowany produkt"],
  expiring_coupon: ["Expiring coupon", "Wygasający kupon"],
  restricted_purchase: ["Restricted purchase", "Ograniczony zakup"],
  auth_failure: ["Authentication failure", "Błąd logowania"],
  sync_failure: ["Sync failure", "Błąd synchronizacji"],
  new_receipt: ["New receipt", "Nowy paragon"],
  new_coupon: ["New coupon", "Nowy kupon"],
  ai_classify: ["Ask AI Task for a classification", "Poproś AI Task o klasyfikację"],
  ai_notice: [
    "The selected provider receives the original product name. A cloud provider processes it outside Home Assistant.",
    "Wybrany dostawca otrzymuje oryginalną nazwę produktu. Dostawca chmurowy przetwarza ją poza Home Assistant."
  ],
  explanation: ["Explanation", "Uzasadnienie"],
  model_confidence: ["Model-reported confidence", "Pewność deklarowana przez model"],
  normalized_name: ["Suggested name", "Sugerowana nazwa"],
  product_type: ["Product type", "Typ produktu"],
  import: ["Import local receipts", "Importuj lokalne paragony"],
  source: ["Receipt data", "Dane paragonu"],
  format: ["File format", "Format pliku"],
  json: ["JSON", "JSON"],
  csv: ["CSV", "CSV"],
  store_name: ["Store", "Sklep"],
  manual_receipt: ["Enter a receipt", "Wprowadź paragon"],
  external: ["Receipt reference", "Identyfikator paragonu"],
  add_line: ["Add line", "Dodaj pozycję"],
  document_text: ["Original receipt text", "Tekst oryginalnego paragonu"],
  reconciliation: ["Reconciliation", "Uzgodnienie kwot"],
  reconciled: ["Reconciled", "Uzgodnione"],
  unreconciled: ["Unreconciled", "Niezgodność"],
  account_name: ["Account", "Konto"],
  difference: ["Unexplained difference", "Niewyjaśniona różnica"],
  deposits: ["Deposits", "Kaucje"],
  included: ["Included", "Uwzględniono"],
  historical_prices: ["Historical receipt prices", "Ceny historyczne z paragonów"],
  price_index: ["Household price index", "Domowy indeks cen"],
  comparable: ["Comparable observations", "Porównywalne pozycje"],
  reference_products: ["Reference products", "Produkty w koszyku odniesienia"],
  coverage_percent: ["Coverage (%)", "Pokrycie (%)"],
  reference_start: ["Reference start", "Początek okresu odniesienia"],
  reference_end: ["Reference end", "Koniec okresu odniesienia"],
  index_note: [
    "100 is the reference period. The index uses reference-period quantities for comparable products in both periods.",
    "100 oznacza okres odniesienia. Indeks używa ilości z okresu odniesienia dla porównywalnych produktów w obu okresach."
  ],
  daily: ["Daily", "Dziennie"],
  weekly: ["Weekly", "Tygodniowo"],
  monthly: ["Monthly", "Miesięcznie"],
  annual: ["Annual", "Rocznie"],
  automation: ["Automatic To-do additions", "Automatyczne dodawanie do listy"],
  todo_complete: ["Automatic completion after purchase", "Automatyczne ukończenie po zakupie"],
  add_enabled: ["Enable for this group", "Włącz dla tej grupy"],
  lead_days: ["Lead time (days)", "Wyprzedzenie (dni)"],
  minimum_confidence: ["Minimum confidence (%)", "Minimalna pewność (%)"],
  menu: ["Menu", "Menu"],
  undo: ["Undo", "Cofnij"],
  effective_rule: ["Effective rule", "Obowiązująca reguła"],
  default: ["Default", "Domyślna"],
  merge_category: ["Merge categories", "Scal kategorie"],
  merge_product: ["Merge canonical products", "Scal produkty kanoniczne"],
  destination: ["Destination product", "Produkt docelowy"],
  package: ["Package definition", "Definicja opakowania"],
  size: ["Size per unit in the package", "Rozmiar jednostki w opakowaniu"],
  count: ["Units per package", "Jednostki w opakowaniu"],
  comparison: ["Period comparison", "Porównanie okresów"],
  previous_period: ["Previous period", "Poprzedni okres"],
  change_percent: ["Change (%)", "Zmiana (%)"],
  assignment: ["Assignment ID", "Identyfikator przypisania"],
  coupon_auto: ["Automatic coupon filter", "Filtr automatycznej aktywacji kuponów"],
  coupon_auto_note: [
    "Filter existing automatic activation using offers linked to approved products, groups or categories.",
    "Filtruj włączoną automatyczną aktywację według kuponów powiązanych z zatwierdzonymi produktami, grupami lub kategoriami."
  ],
  coupon_link: ["Link coupon", "Powiąż kupon"],
  applicable_coupons: ["Linked offers", "Powiązane oferty"],
  bulk_mapping: ["Map selected items", "Mapuj zaznaczone pozycje"],
  bulk_shopping: ["Review selected suggestions", "Sprawdź zaznaczone sugestie"],
  history_price: ["Observation history", "Historia obserwacji"]
};
class jt extends S {
  static properties = {
    hass: { attribute: !1 },
    view: { state: !0 },
    result: { state: !0 },
    directory: { state: !0 },
    busy: { state: !0 },
    error: { state: !0 },
    detail: { state: !0 },
    editor: { state: !0 },
    offset: { state: !0 },
    account: { state: !0 },
    aiResult: { state: !0 },
    indexResult: { state: !0 },
    mappingHistory: { state: !0 },
    effective: { state: !0 },
    manualLines: { state: !0 },
    checked: { state: !0 },
    notificationSettings: { state: !0 },
    aiPending: { state: !0 },
    splitRows: { state: !0 },
    splitSource: { state: !0 },
    splitOffset: { state: !0 },
    splitSelection: { state: !0 },
    similarityRows: { state: !0 },
    priceResult: { state: !0 },
    todoDestinations: { state: !0 },
    shrinkage: { state: !0 },
    aiQueue: { state: !0 },
    aiCounts: { state: !0 },
    aiOffset: { state: !0 },
    pdfPages: { state: !0 },
    priceProducts: { state: !0 },
    priceBarcode: { state: !0 },
    splitHistory: { state: !0 }
  };
  narrow = !1;
  filters = {};
  sort = "newest";
  month = "";
  request = 0;
  constructor() {
    super(), this.view = "overview", this.result = null, this.directory = {}, this.busy = !1, this.error = !1, this.detail = null, this.editor = null, this.offset = 0, this.account = "", this.aiResult = null, this.indexResult = [], this.effective = null, this.manualLines = 1, this.notificationSettings = {}, this.aiPending = !1, this.checked = /* @__PURE__ */ new Set(), this.mappingHistory = [], this.splitRows = [], this.splitSource = "", this.splitOffset = 0, this.splitSelection = /* @__PURE__ */ new Set(), this.similarityRows = [], this.priceResult = null, this.todoDestinations = {}, this.shrinkage = [], this.aiQueue = [], this.aiCounts = {}, this.aiOffset = 0, this.pdfPages = 0, this.priceProducts = [], this.priceBarcode = "", this.splitHistory = [];
  }
  static styles = nt`
    :host { display:block; min-height:100%; color:var(--primary-text-color); background:var(--primary-background-color); }
    header { display:flex; align-items:center; gap:12px; padding: 14px 20px; background:var(--app-header-background-color,var(--primary-color)); color:var(--app-header-text-color,white); }
    header h1 { font-size:1.25rem; font-weight:500; margin:0; }
    nav { display:flex; gap:6px; overflow:auto; padding:8px 20px; background:var(--card-background-color); border-bottom:1px solid var(--divider-color); }
    nav button { white-space:nowrap; border-color:transparent; }
    nav [aria-current=page] { border-color:var(--primary-color); color:var(--primary-color); }
    main { max-width:1420px; margin:auto; padding:16px 20px 36px; }
    h2 { font-size:1.45rem; margin:8px 0 16px; }
    h3 { font-size:1rem; margin:18px 0 8px; }
    section, details, form, .table { background:var(--card-background-color); border:1px solid var(--divider-color); border-radius:12px; padding:14px; margin:8px 0; }
    details form { border:0; padding:0; }
    form, .actions { display:flex; gap:10px; align-items:end; flex-wrap:wrap; }
    label { display:grid; gap:4px; font-size:.85rem; max-width:100%; }
    button, select, input, textarea { font:inherit; border:1px solid var(--divider-color); border-radius:8px; padding:8px 10px; color:inherit; background:var(--card-background-color); min-height:36px; box-sizing:border-box; }
    button { cursor:pointer; }
    button:disabled { opacity:.5; cursor:default; }
    button:focus-visible, input:focus-visible, select:focus-visible { outline:2px solid var(--primary-color); outline-offset:2px; }
    textarea { width:min(600px,75vw); }
    fieldset { display:flex; flex-wrap:wrap; gap:8px; width:100%; min-width:0; border:1px solid var(--divider-color); border-radius:8px; }
    pre { white-space: pre-wrap; overflow-wrap: anywhere; }
    .primary { background:var(--primary-color); color:var(--text-primary-color,white); border-color:transparent; }
    .table { overflow:auto; padding:0; }
    table { border-collapse:collapse; width:100%; }
    th, td { padding:10px 12px; text-align:start; border-bottom:1px solid var(--divider-color); }
    th { color:var(--secondary-text-color); font-weight:500; }
    tbody tr:last-child td { border-bottom:0; }
    .error { color:var(--error-color); }
    @media(max-width:600px) {
      main, nav, header { padding-inline:12px; }
      label { flex:1 1 43%; }
      input, select { width:100%; }
    }
  `;
  t(t) {
    return qt[t]?.[this.hass?.language?.startsWith("pl") ? 1 : 0] ?? t.replaceAll("_", " ");
  }
  firstUpdated() {
    this.load();
  }
  async loadSplit(t, e = 0) {
    this.error = !1;
    try {
      this.splitRows = await this.hass.callWS({ type: "basketiq/query", view: "split_items", filters: { product: t }, offset: e }), t !== this.splitSource && (this.splitSelection = /* @__PURE__ */ new Set()), this.splitSource = t, this.splitOffset = e;
    } catch {
      this.error = !0;
    }
  }
  splitForm() {
    return r`<details><summary>${this.t("split_product")}</summary>
      <form @submit=${(t) => {
      this.loadSplit(this.formData(t).source);
    }}>
        ${this.select("source", this.directory.products ?? [], this.splitSource, !1)}
        <button>${this.t("split_items")}</button>
      </form>
      ${this.splitRows.length ? r`<ul>${this.splitRows.map((t) => r`<li><label>
        <input type="checkbox" .checked=${this.splitSelection.has(String(t.id))} @change=${(e) => {
      const i = new Set(this.splitSelection);
      e.target.checked ? i.add(String(t.id)) : i.delete(String(t.id)), this.splitSelection = i;
    }}>${[t.purchased, t.account_name, t.name, t.quantity, t.unit, this.value(t.total, "total", String(t.currency ?? ""))].join(" · ")}
      </label></li>`)}</ul>` : n}
      ${this.splitOffset ? r`<button @click=${() => {
      this.loadSplit(this.splitSource, this.splitOffset - 25);
    }}>${this.t("previous")}</button>` : n}
      ${this.splitRows.length === 25 ? r`<button @click=${() => {
      this.loadSplit(this.splitSource, this.splitOffset + 25);
    }}>${this.t("next")}</button>` : n}
      ${this.splitSelection.size ? r`<form @submit=${async (t) => {
      const { destination: e, name: i, future: s } = this.formData(t);
      await this.edit("split", {
        source: this.splitSource,
        items: [...this.splitSelection],
        ...i ? { name: i } : { destination: e },
        future: s === "on"
      }, !1) && (this.splitSelection = /* @__PURE__ */ new Set(), await this.loadSplit(this.splitSource), await this.load());
    }}>
        ${this.select("destination", (this.directory.products ?? []).filter((t) => t.id !== this.splitSource))}
        <label>${this.t("name")}<input name="name" maxlength="191"></label>
        <label><input name="future" type="checkbox">${this.t("future_matches")}</label>
        <button>${this.t("split_product")} (${this.splitSelection.size})</button>
      </form>` : n}
      ${this.splitHistory.length ? r`<h3>${this.t("split_history")}</h3>
        ${this.table(this.splitHistory.map((t) => {
      const e = (s) => this.directory.products?.find((a) => a.id === s)?.name ?? s, i = Object.entries(t.impact ?? {}).map(([s, a]) => {
        const { amount: c, unknown: l } = a;
        return [this.value(c, "total", s), l ? `${l} · ${this.t("unknown")}` : ""].filter(Boolean).join(" + ");
      }).join("; ");
      return { ...t, source: e(t.source), destination: e(t.destination), lines_moved: t.lines, mapped_expenditure: i };
    }), ["stamp", "source", "destination", "lines_moved", "mapped_expenditure", "undone"], {
      action: "undo_split",
      run: async (t) => {
        t.undone || (await this.edit("undo_split", { operation: t.operation }, !1), this.error || (this.splitSource && await this.loadSplit(this.splitSource), await this.load()));
      }
    })}` : n}
    </details>`;
  }
  todoChoices() {
    return [{ id: "owned", name: this.t("owned") }, ...(this.todoDestinations.entities ?? []).filter((t) => t.supported)];
  }
  todoForm() {
    const t = this.todoDestinations.settings ?? {};
    return r`<details><summary>${this.t("todo_destination")}</summary><p>${this.t("todo_provider_limit")}</p>
      ${(this.todoDestinations.entities ?? []).filter((e) => !e.supported).map((e) => r`<p>${e.name} · ${this.t("unsupported")}</p>`)}
      ${["default", "product", "category"].map((e) => r`<form @submit=${(i) => {
      this.edit("todo_destination", { scope: e, ...this.formData(i) });
    }}>
        ${e === "default" ? r`<strong>${this.t(e)}</strong>` : this.select("target", e === "product" ? this.directory.products ?? [] : this.directory.categories ?? [], "", !1)}
        ${this.select("entity", this.todoChoices(), e === "default" ? String(t.default ?? "owned") : "", e !== "default")}
        <button>${this.t("save")}</button>
      </form>`)}
      ${["product", "category"].map((e) => Object.entries(t[e] ?? {}).map(([i, s]) => r`<p>${(e === "product" ? this.directory.products : this.directory.categories)?.find((a) => a.id === i)?.name ?? i} · ${s}</p>`))}
    </details>`;
  }
  async load() {
    const t = ++this.request;
    this.busy = !0, this.error = !1;
    try {
      const e = await this.hass.callWS({ type: "basketiq/query", view: "directory" });
      if (t !== this.request) return;
      this.directory = e, this.account ||= String(e.accounts[0]?.id ?? "");
      const i = ["categories", "diagnostics"].includes(this.view) ? "directory" : this.view === "analytics" ? "overview" : this.view === "settings" ? "rules" : this.view, s = await (["coupons", "loyalty"].includes(i) && !this.account ? Promise.resolve(null) : this.hass.callWS({
        type: "basketiq/query",
        view: i,
        filters: this.filters,
        sort: this.sort,
        offset: this.offset,
        ...this.account ? { account: this.account } : {},
        ...this.month ? { month: this.month } : {}
      }));
      if (t === this.request && (this.result = s), i === "prices") {
        const a = await this.hass.callWS({ type: "basketiq/query", view: "price_index", filters: this.filters });
        t === this.request && (this.indexResult = a);
        const c = await this.hass.callWS({ type: "basketiq/query", view: "shrinkflation", filters: this.filters, offset: this.offset });
        t === this.request && (this.shrinkage = c ?? []);
      }
      if (i === "rules") {
        const a = await this.hass.callWS({ type: "basketiq/query", view: "notification_settings" });
        t === this.request && (this.notificationSettings = a);
      }
      if (i === "suggestions") {
        const a = await this.hass.callWS({ type: "basketiq/query", view: "todo_destinations" });
        t === this.request && (this.todoDestinations = a ?? {});
      }
      if (i === "mapping" || i === "products") {
        const a = await this.hass.callWS({ type: "basketiq/query", view: "split_history" });
        t === this.request && (this.splitHistory = a ?? []);
      }
      if (i === "mapping") {
        const a = await this.hass.callWS({ type: "basketiq/query", view: "mapping_history" });
        t === this.request && (this.mappingHistory = a), Object.keys(this.hass.states).some((c) => c.startsWith("ai_task.")) && await this.loadQueue(this.aiOffset, t);
      }
    } catch {
      t === this.request && (this.error = !0);
    } finally {
      t === this.request && (this.busy = !1);
    }
  }
  navigate(t) {
    this.view = t, this.detail = this.editor = this.aiResult = this.effective = null, this.priceResult = null, this.priceProducts = [], this.offset = 0, this.filters = {}, this.checked = /* @__PURE__ */ new Set(), this.result = null, this.load();
  }
  async edit(t, e, i = !0) {
    if (!this.busy) {
      this.aiPending = ["classify", "receipt_image", "explain"].includes(t), this.busy = !0, this.error = !1;
      try {
        const s = await this.hass.callWS({ type: "basketiq/edit", operation: t, data: e });
        return i && (this.editor = null, this.checked = /* @__PURE__ */ new Set(), await this.load()), s;
      } catch {
        this.error = !0;
      } finally {
        this.aiPending = !1, this.busy = !1;
      }
    }
  }
  async action(t, e = {}) {
    this.error = !1;
    try {
      await this.hass.callService("basketiq", t, e), await this.load();
    } catch {
      this.error = !0;
    }
  }
  value(t, e = "", i) {
    if (t == null || t === "") return "—";
    if (typeof t == "boolean") return this.t(t ? "yes" : "no");
    if (typeof t == "object" && "numerator" in t) {
      const s = t;
      return this.value(s.numerator / s.denominator, e, i);
    }
    if (typeof t == "number") {
      const s = i && !["receipts", "known_totals", "incomplete", "unknown_lines", "utilized_percent", "lines", "observations", "reconciled", "unreconciled", "change_percent"].includes(e);
      return new Intl.NumberFormat(this.hass.language, s ? { style: "currency", currency: i, maximumFractionDigits: 4 } : { maximumFractionDigits: 4 }).format(s ? t / 100 : t);
    }
    return ["status", "scope", "kind", "purpose"].includes(e) ? this.t(String(t)) : String(t);
  }
  table(t, e, i) {
    return t.length ? r`<div class="table"><table><thead><tr>
      ${i?.select ? r`<th scope="col">${this.t("selected")}</th>` : n}
      ${e.map((s) => r`<th scope="col">${this.t(s)}</th>`)}
      ${i?.action ? r`<th scope="col">${this.t(i.action)}</th>` : n}
      </tr></thead><tbody>${t.map((s) => r`<tr>
      ${i?.select ? r`<td>${i.select(s) ? r`<input type="checkbox"
        aria-label=${`${this.t("selected")} ${s.name ?? ""}`}
        .checked=${this.checked.has(i.select(s))} @change=${(a) => {
      const c = i.select(s), l = new Set(this.checked);
      a.target.checked ? l.add(c) : l.delete(c), this.checked = l;
    }}>` : n}</td>` : n}
      ${e.map((a) => r`<td>${this.value(s[a], a, i?.money ? String(s.currency || "") : void 0)}</td>`)}
      ${i?.action ? r`<td><button @click=${() => i.run(s)}>${this.t(i.action)}</button></td>` : n}
      </tr>`)}</tbody></table></div>` : r`<p>${this.t("empty")}</p>`;
  }
  select(t, e, i = "", s = !0) {
    return r`<label>${this.t(t.replace(/\d+$/, ""))}<select name=${t} .value=${i} ?required=${!s}>
      ${s ? r`<option value="">${this.t("any")}</option>` : n}
      ${e.map((a) => r`<option .value=${String(a.id)} ?selected=${i === a.id}>${a.name}</option>`)}
    </select></label>`;
  }
  choices(t) {
    return t.map((e) => ({ id: e, name: this.t(e) }));
  }
  formData(t) {
    return t.preventDefault(), Object.fromEntries(new FormData(t.currentTarget));
  }
  filtersForm() {
    const t = this.directory, e = String(this.filters.search ?? "");
    return r`<form @submit=${(i) => {
      const { sort: s, ...a } = this.formData(i);
      this.sort = s || "newest", this.filters = Object.fromEntries(Object.entries(a).filter(([, c]) => c !== "").map(([c, l]) => [c, ["minimum", "maximum"].includes(c) ? Number(l) : l])), this.offset = 0, this.editor = null, this.checked = /* @__PURE__ */ new Set(), this.load();
    }}>
      <label>${this.t("search")}<input name="search" .value=${e} maxlength="191"></label>
      ${["start", "end"].map((i) => r`<label>${this.t(i)}<input name=${i} type="date" .value=${String(this.filters[i] ?? "")}></label>`)}
      ${this.select("account", t.accounts ?? [], String(this.filters.account ?? ""))}
      ${this.select("retailer", [...new Set((t.accounts ?? []).map((i) => i.retailer))].map((i) => ({ id: i, name: i })), String(this.filters.retailer ?? ""))}
      ${this.select("member", t.members ?? [], String(this.filters.member ?? ""))}
      ${this.select("category", t.categories ?? [], String(this.filters.category ?? ""))}
      ${this.select("product", t.products ?? [], String(this.filters.product ?? ""))}
      ${this.select("equivalent", t.groups ?? [], String(this.filters.equivalent ?? ""))}
      ${this.view === "receipts" ? r`${["minimum", "maximum"].map((i) => r`<label>${this.t(i)}
        <input type="number" step="1" name=${i} .value=${String(this.filters[i] ?? "")}></label>`)}
        ${this.select("sort", this.choices(["newest", "oldest", "highest"]), this.sort, !1)}` : n}
      <button class="primary">${this.t("search")}</button>
    </form>`;
  }
  download(t, e) {
    const i = URL.createObjectURL(new Blob([t], { type: "application/octet-stream" })), s = document.createElement("a");
    s.href = i, s.download = e, s.click(), setTimeout(() => URL.revokeObjectURL(i), 1e3);
  }
  async receipt(t) {
    this.error = !1, this.pdfPages = 0;
    try {
      this.detail = await this.hass.callWS({ type: "basketiq/query", view: "receipt", account: t.account, external: t.external });
    } catch {
      this.error = !0;
    }
  }
  catalogEditor(t) {
    const e = this.editor?.kind === t ? this.editor : null;
    return r`<form @submit=${(i) => {
      const s = this.formData(i);
      this.edit("catalog", {
        kind: t,
        name: s.name,
        ...e ? { key: e.id } : {},
        ...t === "category" ? { parent: s.parent || null, archived: !!s.archived } : {},
        ...t === "product" ? { category: s.category || null, equivalent: s.equivalent || null } : {}
      });
    }}>
      <label>${this.t(t)}<input name="name" required maxlength="191" .value=${String(e?.name ?? "")}></label>
      ${t === "category" ? r`${this.select("parent", this.directory.categories ?? [], String(e?.parent ?? ""))}
        <label>${this.t("archived")}<input name="archived" type="checkbox" .checked=${!!e?.archived}></label>` : n}
      ${t === "product" ? r`${this.select("category", this.directory.categories ?? [], String(e?.category ?? ""))}
        ${this.select("equivalent", this.directory.groups ?? [], String(e?.equivalent ?? ""))}` : n}
      <button class="primary">${this.t(e ? "save" : "create")}</button>
      ${e ? r`<button type="button" @click=${() => {
      this.editor = null;
    }}>${this.t("close")}</button>` : n}
    </form>`;
  }
  async loadQueue(t, e = this.request) {
    try {
      const i = await this.hass.callWS({ type: "basketiq/query", view: "ai_queue", offset: t });
      e === this.request && (this.aiQueue = i.rows, this.aiCounts = i.counts, this.aiOffset = t);
    } catch {
      e === this.request && (this.error = !0);
    }
  }
  queueForm() {
    const t = Object.keys(this.hass.states).filter((e) => e.startsWith("ai_task."));
    return !t.length || this.view !== "mapping" ? n : r`<details><summary>${this.t("ai_queue")}</summary><p>${this.t("ai_notice")}</p>
      ${this.checked.size ? r`<form @submit=${(e) => {
      const i = this.formData(e);
      this.edit("queue_ai", { entity: i.ai, items: [...this.checked], batch_size: Number(i.batch_size) });
    }}>
        ${this.select("ai", t.map((e) => ({ id: e, name: e })), "", !1)}
        <label>${this.t("batch_size")}<input type="number" name="batch_size" min="1" max="20" value="5" required></label>
        <button>${this.t("queue_ai")}</button>
      </form>` : n}
      <button @click=${() => {
      this.loadQueue(this.aiOffset);
    }}>${this.t("refresh")}</button>
      ${Object.keys(this.aiCounts).length ? r`<p>${this.t("ai_progress")} · ${Object.entries(this.aiCounts).map(([e, i]) => `${this.t(e)} ${i}`).join(" · ")}</p>` : n}
      ${this.aiOffset > 0 ? r`<button @click=${() => {
      this.loadQueue(this.aiOffset - 25);
    }}>${this.t("previous")}</button>` : n}
      ${this.aiQueue.length === 25 ? r`<button @click=${() => {
      this.loadQueue(this.aiOffset + 25);
    }}>${this.t("next")}</button>` : n}
      ${this.table(this.aiQueue, ["name", "entity", "status", "attempts", "normalized_name", "category", "group", "model_confidence", "explanation"])}
      ${this.aiQueue.filter((e) => ["queued", "running", "failed", "cancelled"].includes(String(e.status))).map((e) => r`
        <button @click=${() => {
      ["queued", "running"].includes(String(e.status)) ? this.edit("cancel_queued_ai", { key: e.id }) : this.edit("queue_ai", { entity: e.entity, items: [e.item], batch_size: e.batch_size });
    }}>
          ${this.t(["queued", "running"].includes(String(e.status)) ? "cancel_ai" : "retry_ai")} · ${e.name}
        </button>`)}
    </details>`;
  }
  mapping(t) {
    return r`
      ${this.splitForm()}
      ${this.queueForm()}
      ${this.view === "mapping" ? r`<details><summary>${this.t("history")}</summary>
        ${this.table(this.mappingHistory.map((e) => ({ ...e, previous_mapping: e.previous })), ["stamp", "assignment", "previous_mapping", "current"], { action: "undo", run: (e) => {
      this.edit("undo", { change: e.id });
    } })}
      </details>` : n}
      <details><summary>${this.t("product")}</summary>
        ${this.catalogEditor("product")}
        ${this.table(this.directory.products ?? [], ["name", "category", "equivalent"], { action: "edit", run: (e) => {
      this.editor = { ...e, kind: "product" };
    } })}
      </details>
      <details><summary>${this.t("merge_product")}</summary>
        <form @submit=${(e) => {
      this.edit("merge_product", this.formData(e));
    }}>
          ${this.select("source", this.directory.products ?? [], "", !1)}
          ${this.select("destination", this.directory.products ?? [], "", !1)}
          <button>${this.t("merge_product")}</button>
        </form>
      </details>
      ${this.table(t, ["name", "retailer", "occurrences", "canonical_name"], { action: "edit", select: (e) => String(e.sample_item), run: (e) => {
      this.editor = { ...e, kind: "assignment" }, this.aiResult = null, this.similarityRows = [];
    } })}
      ${this.checked.size ? r`<form @submit=${(e) => {
      const { product: i } = this.formData(e);
      this.edit("assign", { assignments: [...this.checked].map((s) => ({ scope: "item", target: s, canonical: i })) });
    }}>
        ${this.select("product", this.directory.products ?? [], "", !1)}
        <button class="primary">${this.t("bulk_mapping")} (${this.checked.size})</button>
      </form>` : n}
      ${this.editor?.kind === "assignment" ? r`
        <form @submit=${(e) => {
      const i = this.formData(e), a = this.editor[{ item: "sample_item", retailer_product: "product", gtin: "gtin" }[i.scope] ?? ""];
      this.edit("assign", { assignments: [{ scope: i.scope, target: a, canonical: i.product || null }] });
    }}>
          <strong>${this.editor.name}</strong>
          ${this.select("scope", this.choices(["item", ...this.editor.product ? ["retailer_product"] : [], ...this.editor.gtin ? ["gtin"] : []]), "item", !1)}
          ${this.select(
      "product",
      this.directory.products ?? [],
      String(this.editor.canonical ?? this.directory.products?.find((e) => String(e.name).toLowerCase().trim() === String(this.editor?.name).toLowerCase().trim())?.id ?? "")
    )}
          <button class="primary">${this.t("assignments")}</button>
        </form>
        <button @click=${async () => {
      const e = await this.edit("similarity", { item: this.editor?.sample_item }, !1);
      this.similarityRows = e ?? [];
    }}>${this.t("similarity")}</button>
        ${this.table(
      this.similarityRows.map((e) => ({ ...e, reasons: String(e.reasons).split(", ").map((i) => this.t(i)).join(", ") })),
      ["name", "score", "reasons"]
    )}
        ${this.editor.product ? r`<details><summary>${this.t("package")}</summary>
          <form @submit=${(e) => {
      const i = this.formData(e);
      this.edit("package", { ...i, count: Number(i.count), product: this.editor?.product });
    }}>
            <label>${this.t("size")}<input name="size" required></label>
            ${this.select("unit", this.choices(["g", "kg", "ml", "l", "piece"]), "ml", !1)}
            <label>${this.t("count")}<input type="number" name="count" min="1" max="1000" value="1" required></label>
            <button>${this.t("save")}</button>
          </form>
        </details>` : n}
        ${Object.keys(this.hass.states).some((e) => e.startsWith("ai_task.")) ? r`
          <details><summary>${this.t("ai_classify")}</summary><p>${this.t("ai_notice")}</p>
          <form @submit=${async (e) => {
      const i = this.formData(e);
      this.aiResult = await this.edit("classify", { entity: i.ai, item: this.editor?.sample_item }, !1) ?? null;
    }}>
            ${this.select("ai", Object.keys(this.hass.states).filter((e) => e.startsWith("ai_task.")).map((e) => ({ id: e, name: e })), "", !1)}
            <button>${this.t("ai_classify")}</button>
          </form>
          ${this.aiResult ? this.table([this.aiResult], ["normalized_name", "category", "group", "model_confidence", "explanation"]) : n}
          </details>` : n}` : n}`;
  }
  budget(t) {
    return r`<form @submit=${(e) => {
      const { month: i } = this.formData(e);
      this.month = i, this.load();
    }}><label>${this.t("date")}<input type="month" name="month" .value=${this.month}></label><button>${this.t("refresh")}</button></form>
    ${this.table(
      t,
      ["name", "currency", "scope", "actual", "remaining", "utilized_percent", "forecast", "daily_allowance", "expected_overspending"],
      { money: !0, action: "edit", run: (e) => {
        this.editor = e;
      } }
    )}
    <form @submit=${(e) => {
      const { amount: i, threshold: s, ...a } = this.formData(e);
      this.edit("budget", { ...a, amount: Number(i), threshold: Number(s) });
    }}>
      ${["name", "currency", "target"].map((e) => r`<label>${this.t(e)}<input name=${e} .value=${String(this.editor?.[e] ?? "")} ?required=${e !== "target"}></label>`)}
      ${this.select("scope", this.choices(["household", "category", "equivalent", "product", "member", "retailer"]), String(this.editor?.scope ?? "household"), !1)}
      <label>${this.t("period")}<input type="month" name="period" .value=${String(this.editor?.period ?? "")}></label>
      <label>${this.t("amount_minor")}<input name="amount" type="number" min="1" .value=${String(this.editor?.amount ?? "")} required></label>
      <label>${this.t("threshold")}<input name="threshold" type="number" min="1" max="100" .value=${String(this.editor?.threshold ?? 80)} required></label>
      <button class="primary">${this.t("save")}</button>
    </form>`;
  }
  imageForm() {
    const t = Object.keys(this.hass.states).filter((e) => e.startsWith("ai_task."));
    return t.length ? r`<details><summary>${this.t("receipt_image")}</summary><p>${this.t("image_notice")}</p>
      <form @submit=${async (e) => {
      const { ai: i, source: s } = this.formData(e);
      this.aiResult = await this.edit("receipt_image", { entity: i, source: s }, !1) ?? null;
    }}>
        ${this.select("ai", t.map((e) => ({ id: e, name: e })), "", !1)}
        <label>${this.t("source")}<input name="source" placeholder="media-source://media_source/local/receipt.jpg" maxlength="512" required></label>
        <button>${this.t("receipt_image")}</button>
      </form>
      ${this.aiResult?.draft ? r`
        ${this.aiResult.valid ? n : r`<p class="error">${this.t("correct_draft")}</p>`}
        <form @submit=${(e) => {
      this.edit("import", { ...this.formData(e), format: "json" }).then(() => {
        this.error || (this.aiResult = null);
      });
    }}>
          <label>${this.t("review_receipt")}<textarea name="source" rows="10" maxlength="500000" required .value=${String(this.aiResult.draft)}></textarea></label>
          <button>${this.t("import")}</button>
        </form>` : n}
    </details>` : n;
  }
  manualForm() {
    return r`<details><summary>${this.t("manual_receipt")}</summary><form @submit=${(t) => {
      const e = this.formData(t), i = Array.from({ length: this.manualLines }, (s, a) => ({
        name: e[`name${a}`],
        quantity: e[`quantity${a}`],
        unit: e[`unit${a}`],
        total: Number(e[`total${a}`]),
        refund: e[`refund${a}`] === "on"
      }));
      this.edit("import", { format: "json", source: JSON.stringify({
        external: e.external,
        purchased: e.purchased,
        currency: e.currency.toUpperCase(),
        total: Number(e.total),
        items: i
      }) });
    }}>
      <label>${this.t("external")}<input name="external" maxlength="191" required></label>
      <label>${this.t("date")}<input type="datetime-local" name="purchased" required></label>
      <label>${this.t("currency")}<input name="currency" maxlength="3" pattern="[A-Za-z]{3}" required></label>
      <label>${this.t("total")}<input type="number" step="1" name="total" required></label>
      ${Array.from({ length: this.manualLines }, (t, e) => r`
        <fieldset><legend>${this.t("item")} ${e + 1}</legend>
          <label>${this.t("name")}<input name=${`name${e}`} maxlength="191" required></label>
          <label>${this.t("quantity")}<input name=${`quantity${e}`} value="1" required></label>
          ${this.select(`unit${e}`, this.choices(["piece", "g", "kg", "ml", "l"]), "piece", !1)}
          <label>${this.t("amount")}<input type="number" step="1" name=${`total${e}`} required></label>
          <label>${this.t("refund")}<input type="checkbox" name=${`refund${e}`}></label>
        </fieldset>`)}
      <button type="button" ?disabled=${this.manualLines >= 100} @click=${() => {
      this.manualLines++;
    }}>${this.t("add_line")}</button>
      <button class="primary">${this.t("save")}</button>
    </form></details>`;
  }
  importForm() {
    return r`<details><summary>${this.t("import")}</summary>
      <form @submit=${(t) => {
      this.edit("import", this.formData(t));
    }}>
        ${this.select("format", this.choices(["json", "csv"]), "json", !1)}
        <label>${this.t("source")}<textarea name="source" rows="5" maxlength="500000" required></textarea></label>
        <button class="primary">${this.t("import")}</button>
      </form>
    </details>`;
  }
  automationForm() {
    return r`<details><summary>${this.t("todo_complete")}</summary>
      <form @submit=${(t) => {
      const { equivalent: e, enabled: i } = this.formData(t);
      this.edit("rule", { scope: "equivalent", target: e, purpose: "todo_complete", enabled: i === "enabled" });
    }}>
        ${this.select("equivalent", this.directory.groups ?? [], "", !1)}
        ${this.select("enabled", this.choices(["enabled", "excluded"]), "excluded", !1)}
        <button>${this.t("save")}</button>
      </form>
    </details><details><summary>${this.t("automation")}</summary>
      <form @submit=${(t) => {
      const e = this.formData(t);
      this.edit("automation", {
        equivalent: e.equivalent,
        add_enabled: !!e.add_enabled,
        lead_days: Number(e.lead_days),
        minimum_confidence: Number(e.minimum_confidence)
      });
    }}>
        ${this.select("equivalent", this.directory.groups ?? [], "", !1)}
        <label>${this.t("add_enabled")}<input type="checkbox" name="add_enabled"></label>
        <label>${this.t("lead_days")}<input type="number" name="lead_days" min="0" max="3" value="2" required></label>
        <label>${this.t("minimum_confidence")}<input type="number" name="minimum_confidence" min="1" max="100" value="70" required></label>
        <button class="primary">${this.t("save")}</button>
      </form>
    </details>`;
  }
  notificationForm() {
    const t = Object.keys(this.hass.states).filter((l) => l.startsWith("notify.")), e = [
      "budget_threshold",
      "budget_exceeded",
      "predicted_overspending",
      "unmapped_product",
      "restricted_purchase",
      "auth_failure",
      "sync_failure",
      "expiring_coupon",
      "new_receipt",
      "new_coupon",
      "price_increase",
      "price_decrease",
      "unusual_spending",
      "premature_repeat",
      "replenishment"
    ], i = this.notificationSettings, s = i.thresholds ?? {}, a = Object.keys(this.hass.states).filter((l) => l.startsWith("script.")), c = i.entities ?? [i.entity];
    return r`<details><summary>${this.t("notifications")}</summary><form @submit=${(l) => {
      const u = this.formData(l);
      this.edit("notification_settings", {
        entities: t.filter((d) => u[d] === "on"),
        scripts: a.filter((d) => u[d] === "on"),
        grouped: u.grouped === "on",
        thresholds: {
          price: Number(u.price_threshold),
          spending: Number(u.spending_threshold),
          repeat_days: Number(u.repeat_days),
          coupon_days: Number(u.coupon_days)
        },
        cooldown: Number(u.cooldown),
        quiet_start: u.quiet_start,
        quiet_end: u.quiet_end,
        snooze_until: u.snooze_until,
        kinds: e.filter((d) => u[d] === "on")
      });
    }}>
        <fieldset><legend>${this.t("recipients")}</legend>${t.map((l) => r`<label>${l}
          <input type="checkbox" name=${l} .checked=${c.includes(l)}></label>`)}</fieldset>
        ${a.length ? r`<fieldset><legend>${this.t("notify_scripts")}</legend>${a.map((l) => r`<label>${l}
          <input type="checkbox" name=${l} .checked=${(i.scripts ?? []).includes(l)}></label>`)}</fieldset>` : n}
        <label>${this.t("grouped")}<input type="checkbox" name="grouped" .checked=${!!i.grouped}></label>
        ${[["price_threshold", "price", 20, 1e3], ["spending_threshold", "spending", 100, 1e3], ["repeat_days", "repeat_days", 4, 90], ["coupon_days", "coupon_days", 1, 30]].map(
      ([l, u, d, p]) => r`<label>${this.t(String(l))}<input name=${l} type="number" min="1" max=${p}
            .value=${String(s[String(u)] ?? d)} required></label>`
    )}
        <label>${this.t("cooldown")}<input type="number" min="0" max="1440" name="cooldown" .value=${String(i.cooldown ?? 0)} required></label>
        ${["quiet_start", "quiet_end"].map((l) => r`<label>${this.t(l)}<input type="time" name=${l} .value=${String(i[l] ?? "")}></label>`)}
        <label>${this.t("snooze_until")}<input type="date" name="snooze_until" .value=${String(i.snooze_until ?? "")}></label>
        <fieldset><legend>${this.t("notifications")}</legend>${e.map((l) => r`<label>${this.t(l)}
          <input type="checkbox" name=${l} .checked=${(i.kinds ?? []).includes(l)}></label>`)}</fieldset>
        <button class="primary">${this.t("save")}</button>
      </form></details>`;
  }
  couponFilter() {
    return r`<details><summary>${this.t("coupon_auto")}</summary><p>${this.t("coupon_auto_note")}</p>
      <form @submit=${(t) => {
      const { account: e, enabled: i } = this.formData(t);
      this.edit("rule", {
        scope: e ? "account" : "household",
        target: e || "household",
        purpose: "coupon_auto",
        enabled: i === "inherit" ? null : i === "enabled"
      });
    }}>
        ${this.select("account", this.directory.accounts ?? [])}
        ${this.select("enabled", this.choices(["enabled", "excluded", "inherit"]), "enabled", !1)}
        <button>${this.t("save")}</button>
      </form>
      ${Object.entries({ product: "products", group: "groups", category: "categories" }).map(([t, e]) => r`
        <form @submit=${(i) => {
      const s = this.formData(i);
      this.edit("rule", { scope: t, target: s[t], purpose: "coupon_auto", enabled: s.enabled === "enabled" });
    }}>
          ${this.select(t, this.directory[e] ?? [], "", !1)}
          ${this.select("enabled", this.choices(["enabled", "excluded"]), "enabled", !1)}
          <button>${this.t("save")}</button>
        </form>`)}
    </details>`;
  }
  aiAnalysis() {
    const t = Object.keys(this.hass.states).filter((e) => e.startsWith("ai_task."));
    return t.length ? r`<details><summary>${this.t("ai_analysis")}</summary><p>${this.t("ai_analysis_notice")}</p>
      <form @submit=${async (e) => {
      const { ai: i, period: s } = this.formData(e);
      this.aiResult = await this.edit("explain", { entity: i, period: s }, !1) ?? null;
    }}>
        ${this.select("ai", t.map((e) => ({ id: e, name: e })), "", !1)}
        ${this.select("period", this.choices(["week", "month"]), "week", !1)}
        <button>${this.t("ai_analysis")}</button>
      </form>
      ${this.aiResult?.explanation ? r`<p>${this.aiResult.explanation}</p>` : n}
      ${this.aiResult?.facts ? this.table(
      this.aiResult.facts.comparison ?? [],
      ["currency", "previous_period", "current", "change_percent"],
      { money: !0, run: () => {
      } }
    ) : n}
    </details>` : n;
  }
  content() {
    const t = Array.isArray(this.result) ? this.result : [], e = this.result;
    switch (this.view) {
      case "overview":
      case "analytics":
        return r`
          ${this.table(e?.currency_totals ?? [], ["currency", "actual_paid", "known_savings", "receipts", "average_basket", "median_basket", "incomplete"], { money: !0, run: () => {
        } })}
          ${this.table(e?.expenditure ?? [], ["currency", "product_expenditure", "analyzed_expenditure", "excluded_expenditure", "returns", "unknown_lines"], { money: !0, run: () => {
        } })}
          ${this.table(e?.reconciliation ?? [], ["currency", "reconciled", "unreconciled"])}
          ${this.view === "analytics" ? this.aiAnalysis() : n}
          ${this.view === "analytics" ? r`<h3>${this.t("comparison")}</h3>
            ${this.table(e?.comparison ?? [], ["currency", "reference_start", "reference_end", "previous_period", "current", "change_percent"], { money: !0, run: () => {
        } })}` : n}
          ${this.view === "analytics" ? ["daily", "weekly", "monthly", "annual"].map((i) => r`
            <details><summary>${this.t(i)}</summary>${this.table(e?.[i] ?? [], ["period", "currency", "actual_paid", "receipts"], { money: !0, run: () => {
        } })}</details>`) : n}
          ${this.view === "analytics" ? ["category", "retailer", "member", "product", "adjustments"].map((i) => r`
            <h3>${this.t(i)}</h3>${this.table(e?.[i] ?? [], [i === "adjustments" ? "kind" : "target", "currency", "amount"], { money: !0, run: () => {
        } })}`) : n}`;
      case "receipts":
        return this.detail ? r`<section><button @click=${() => {
          this.detail = null;
        }}>${this.t("close")}</button>
          <h3>${this.detail.purchased} · ${this.value(this.detail.total, "total", String(this.detail.currency ?? ""))}</h3>
          <p>${[this.detail.account_name, this.detail.retailer, this.detail.store_name].filter(Boolean).join(" · ")}</p>
          <p>${this.t(this.detail.complete ? "complete" : "incomplete")}</p>
          ${this.detail.reconciliation ? this.table(
          [{ ...this.detail.reconciliation, currency: this.detail.currency }],
          ["status", "difference", "product_expenditure", "deposits", "returns"],
          { money: !0, run: () => {
          } }
        ) : n}
          ${this.detail.complete ? n : r`<button @click=${async () => {
          const i = this.detail;
          await this.edit("retry_receipt", { account: i.account, external: i.external }, !1), this.error || await this.receipt(i);
        }}>${this.t("retry")}</button>`}
          ${!this.detail.document_html && !this.detail.document_pdf ? r`<p>${this.t("reconstructed")}</p>` : n}
          ${this.table((this.detail.items ?? []).map((i) => ({ ...i, currency: this.detail?.currency })), ["name", "quantity", "unit", "price", "total", "refund"], { money: !0, action: "effective_rule", run: (i) => {
          this.editor = i, this.effective = null;
        } })}
          ${this.editor?.id ? r`<form @submit=${async (i) => {
          const s = this.formData(i);
          s.effect === "inspect" ? this.effective = await this.edit("effective_rule", { item: this.editor?.id, purpose: s.purpose }, !1) ?? null : (await this.edit("rule", {
            scope: "item",
            target: this.editor?.id,
            purpose: s.purpose,
            enabled: s.effect === "inherit" ? null : s.effect === "enabled"
          }, !1), this.effective = await this.edit("effective_rule", { item: this.editor?.id, purpose: s.purpose }, !1) ?? null);
        }}>
            <strong>${this.editor.name}</strong>
            ${this.select("purpose", this.choices(["spending", "budgets", "predictions", "prices", "todo", "index", "notifications", "restricted"]), "spending", !1)}
            ${this.select("effect", this.choices(["inspect", "enabled", "excluded", "inherit"]), "inspect", !1)}
            <button>${this.t("effective_rule")}</button>
          </form>` : n}
          ${this.effective ? this.table([this.effective], ["purpose", "included", "scope", "target"]) : n}
          ${this.table(this.detail.adjustments ?? [], ["kind", "name", "amount"])}
          ${this.detail.document_pdf ? r`<details><summary>${this.t("original_pdf")}</summary>
            <form @submit=${async (i) => {
          const s = Number(this.formData(i).page_number), a = this.renderRoot.querySelector("#receipt-pdf"), c = String(this.detail?.document_pdf ?? "");
          if (!(!a || !c || this.busy)) {
            this.busy = !0, this.error = !1;
            try {
              const { renderPdf: l } = await import("./pdf-YbHDqCdP.js");
              this.pdfPages = await l(c, s, a), a.hidden = !1;
            } catch {
              this.error = !0;
            } finally {
              this.busy = !1;
            }
          }
        }}>
              <label>${this.t("page_number")}<input name="page_number" type="number" value="1" min="1"
                max=${this.pdfPages || 1} required></label>
              <button>${this.t("render_pdf")}</button>
              ${this.pdfPages ? r`<span>${this.pdfPages}</span>` : n}
            </form>
            <canvas id="receipt-pdf" hidden style="max-width:100%;height:auto"></canvas>
            <button @click=${() => this.download(
          Uint8Array.from(atob(String(this.detail?.document_pdf)), (i) => i.charCodeAt(0)),
          "basketiq-receipt.pdf"
        )}>${this.t("download_pdf")}</button>
          </details>` : n}
          ${this.detail.document_html ? r`<details><summary>${this.t("document_layout")}</summary>
            <iframe title=${this.t("document_layout")} sandbox .srcdoc=${String(this.detail.document_html)} style="width:100%;height:24rem;border:0"></iframe>
            <button @click=${() => {
          this.download(String(this.detail?.document_html), "basketiq-receipt.html");
        }}>${this.t("download_safe")}</button>
          </details>` : n}
          ${this.detail.document_text ? r`<details><summary>${this.t("document_text")}</summary><pre>${this.detail.document_text}</pre></details>` : n}</section>` : r`${this.manualForm()}${this.importForm()}${this.imageForm()}${this.table(
          t,
          ["purchased", "account_name", "retailer", "total", "complete"],
          { money: !0, action: "receipt", run: (i) => {
            this.receipt(i);
          } }
        )}`;
      case "products":
      case "mapping":
        return this.mapping(t);
      case "categories":
        return r`
        <details><summary>${this.t("merge_category")}</summary>
          <form @submit=${(i) => {
          this.edit("merge_category", this.formData(i));
        }}>
            ${this.select("source", this.directory.categories ?? [], "", !1)}
            ${this.select("destination", this.directory.categories ?? [], "", !1)}
            <button>${this.t("merge_category")}</button>
          </form>
        </details>
        ${this.catalogEditor("category")}
        ${this.table(this.directory.categories ?? [], ["name", "parent", "archived"], { action: "edit", run: (i) => {
          this.editor = { ...i, kind: "category" };
        } })}
        ${this.catalogEditor("group")}
        ${this.table(this.directory.groups ?? [], ["name", "id"], { action: "edit", run: (i) => {
          this.editor = { ...i, kind: "group" };
        } })}`;
      case "coupons":
        return r`${this.couponFilter()}
        ${this.table(t, ["title", "status", "start", "end", "kind"], { action: "coupon_link", run: (i) => {
          this.editor = i;
        } })}
        ${this.editor ? r`<section><h3>${this.editor.title}</h3>
          ${this.table(this.editor.matches ?? [], ["scope", "target"], {
          action: "remove",
          run: (i) => {
            this.edit("coupon_link", { coupon: this.editor?.id, scope: i.scope, target: i.target, enabled: !1 });
          }
        })}
          ${Object.entries({ product: "products", group: "groups", category: "categories" }).map(([i, s]) => r`
            <form @submit=${(a) => {
          const c = this.formData(a);
          this.edit("coupon_link", { coupon: this.editor?.id, scope: i, target: c[i], enabled: !0 });
        }}>
              ${this.select(i, this.directory[s] ?? [], "", !1)}<button>${this.t("coupon_link")}</button>
            </form>`)}
        </section>` : n}`;
      case "loyalty":
        return e ? this.table([e], ["card", "balance"]) : r`<p>${this.t("empty")}</p>`;
      case "prices": {
        const i = (this.directory.accounts ?? []).filter((s) => s.retailer === "biedronka");
        return r`
        ${i.length ? r`<details><summary>${this.t("current_price")}</summary>
          <form @submit=${async (s) => {
          const a = await this.edit("product_search", this.formData(s), !1);
          this.priceProducts = a ?? [];
        }}>
            ${this.select("account", i, "", !1)}
            <label>${this.t("search")}<input name="query" maxlength="191" required></label>
            <button>${this.t("product_search")}</button>
          </form>
          ${this.table(this.priceProducts, ["name", "ean", "retailer_code"], { action: "current_price", run: (s) => {
          s.ean && (this.priceBarcode = String(s.ean));
        } })}
          <form @submit=${async (s) => {
          this.priceResult = await this.edit("current_price", this.formData(s), !1) ?? null;
        }}>
            ${this.select("account", i, "", !1)}
            <label>${this.t("store_name")}<input name="store" required maxlength="24"></label>
            <label>${this.t("ean")}<input name="ean" .value=${this.priceBarcode} required inputmode="numeric" pattern="[0-9]{8,14}"></label>
            <button>${this.t("current_price")}</button>
          </form>
          ${this.priceResult ? this.table([this.priceResult], ["store", "observed", "currency", "current", "regular", "promotional", "available"], { money: !0, run: () => {
        } }) : n}
        </details>` : n}
        <h3>${this.t("historical_prices")}</h3>
        ${this.table(
          t,
          ["name", "retailer", "currency", "unit", "last_observed", "last", "min", "max", "median", "average", "change_percent", "observations"],
          { money: !0, action: "history_price", run: (s) => {
            this.editor = s;
          } }
        )}
        ${this.editor?.history ? this.table(
          this.editor.history.map((s) => ({ ...s, currency: this.editor?.currency })),
          ["date", "price"],
          { money: !0, run: () => {
          } }
        ) : n}
        <h3>${this.t("shrinkflation")}</h3>
        ${this.shrinkage.length ? this.table(
          this.shrinkage,
          ["name", "status", "unit", "before", "after", "old_size", "new_size", "old_price", "new_price"],
          { action: "confirm_package", run: (s) => {
            this.editor = s;
          } }
        ) : r`<p>${this.t("insufficient_evidence")}</p>`}
        ${this.editor?.old_size ? r`<form @submit=${(s) => {
          const { confirmed: a } = this.formData(s);
          this.edit("confirm_shrinkflation", { key: this.editor?.id, confirmed: a === "on", filters: this.filters });
        }}><label><input type="checkbox" name="confirmed" .checked=${this.editor.status === "confirmed_reduction"}>
          ${this.t("confirm_replacement")}</label><button>${this.t("save")}</button></form>` : n}
        <h3>${this.t("price_index")}</h3><p>${this.t("index_note")}</p>
        ${this.table(this.indexResult, ["currency", "reference_start", "reference_end", "index", "coverage_percent", "reference_products", "comparable"])}`;
      }
      case "budgets":
        return this.budget(t);
      case "predictions":
        return r`<p>${this.t("model")}</p>
        ${this.table(
          t,
          ["name", "unit", "last_purchase", "last_quantity", "typical_interval_days", "daily_consumption_estimate", "next_purchase", "suggested_quantity", "status", "confidence", "purchase_days", "seasonal_years"],
          { action: "stock_override", run: (i) => {
            this.editor = i;
          } }
        )}
        ${this.editor?.group ? r`<form @submit=${(i) => {
          const s = this.formData(i);
          this.edit("stock_override", {
            equivalent: this.editor?.group,
            unit: this.editor?.unit,
            quantity: s.quantity || null,
            interval: s.interval ? Number(s.interval) : null
          });
        }}>
          <strong>${this.editor.name} · ${this.editor.unit}</strong>
          <label>${this.t("stock_override")}<input name="quantity" inputmode="decimal"></label>
          <label>${this.t("interval")}<input name="interval" type="number" min="1" max="366"></label>
          <button>${this.t("save")}</button>
        </form>` : n}`;
      case "suggestions":
        return r`${this.todoForm()}${this.automationForm()}<button class="primary" @click=${() => {
          this.edit("generate", {});
        }}>${this.t("generate")}</button>
        ${this.table(t, ["name", "quantity", "unit", "predicted", "status", "destination", "write_status", "confidence"], { action: "edit", select: (i) => ["pending", "accepted", "snoozed"].includes(String(i.status)) ? String(i.id) : void 0, run: (i) => {
          this.editor = i;
        } })}
        ${this.checked.size ? r`<form @submit=${(i) => {
          const { status: s } = this.formData(i);
          this.edit("suggestions", { keys: [...this.checked], status: s });
        }}>
          ${this.select("status", this.choices(["accepted", "rejected", "added"]), "accepted", !1)}
          <button class="primary">${this.t("bulk_shopping")} (${this.checked.size})</button>
        </form>` : n}
        ${this.editor?.coupons ? r`<h3>${this.t("applicable_coupons")}</h3>
          ${this.table(this.editor.coupons, ["title", "retailer", "status", "start", "end"])}` : n}
        ${this.editor && ["pending", "accepted", "snoozed"].includes(String(this.editor.status)) ? r`
          <form @submit=${(i) => {
          const s = this.formData(i);
          this.edit("suggestions", { keys: [this.editor?.id], name: s.name, quantity: s.quantity, status: s.status, ...s.todo_destination ? { destination: s.todo_destination } : {}, ...s.snooze ? { snooze: s.snooze } : {} });
        }}>
            <label>${this.t("name")}<input name="name" required maxlength="191" .value=${String(this.editor.name)}></label>
            <label>${this.t("quantity")}<input name="quantity" required .value=${String(this.editor.quantity)}></label>
            ${this.select("status", this.choices(["added", "accepted", "rejected", "snoozed"]), "added", !1)}
            ${this.select("todo_destination", this.todoChoices())}
            <label>${this.t("snoozed")}<input name="snooze" type="date"></label>
            <button class="primary">${this.t("save")}</button>
          </form>` : n}`;
      case "settings":
        return r`${this.notificationForm()}
        <button @click=${() => {
          this.action("export");
        }}>${this.t("export")}</button>
        <form @submit=${(i) => {
          const { enabled: s, ...a } = this.formData(i);
          this.edit("rule", { ...a, enabled: s === "inherit" ? null : s === "enabled" });
        }}>
          ${this.select("scope", this.choices(["item", "receipt", "product", "equivalent", "category", "account", "retailer"]), "category", !1)}
          <label>${this.t("target")}<input name="target" required .value=${String(this.editor?.target ?? "")}></label>
          ${this.select("purpose", this.choices(["spending", "budgets", "frequency", "inventory", "predictions", "todo", "prices", "index", "notifications", "restricted", "ai"]), "spending", !1)}
          ${this.select("enabled", this.choices(["enabled", "excluded", "inherit"]), "excluded", !1)}
          <button class="primary">${this.t("save")}</button>
        </form>
        ${this.table(t, ["scope", "target", "purpose", "included"])}
        <h3>${this.t("categories")}</h3>${this.table(this.directory.categories ?? [], ["id", "name"])}
        <h3>${this.t("products")}</h3>${this.table(this.directory.products ?? [], ["id", "name"])}
        <h3>${this.t("account")}</h3>${this.table(this.directory.accounts ?? [], ["id", "name", "retailer", "member"])}`;
      default:
        return this.table(
          (this.directory.freshness ?? []).map((i) => ({ ...i, account: this.directory.accounts?.find((s) => s.id === i.account)?.name ?? i.account })),
          ["account", "success", "problem"]
        );
    }
  }
  render() {
    const t = ["receipts", "products", "mapping", "coupons", "prices", "predictions", "suggestions", "settings"].includes(this.view) && !this.detail;
    return r`<header><ha-menu-button .hass=${this.hass} .narrow=${this.narrow}></ha-menu-button><h1>BasketIQ</h1></header>
      <nav aria-label="BasketIQ">${Pt.map((e) => r`<button aria-current=${this.view === e ? "page" : "false"} @click=${() => this.navigate(e)}>${this.t(e)}</button>`)}</nav>
      <main aria-busy=${this.busy}>
        <div class="actions"><h2>${this.t(this.view)}</h2><button @click=${() => {
      this.load();
    }} ?disabled=${this.busy}>${this.t("refresh")}</button></div>
        ${["receipts", "products", "mapping", "prices", "analytics", "predictions"].includes(this.view) && !this.detail ? this.filtersForm() : n}
        ${["coupons", "loyalty"].includes(this.view) ? r`<form @change=${(e) => {
      this.account = e.target.value, this.offset = 0, this.load();
    }}>${this.select("account", this.directory.accounts ?? [], this.account, !1)}</form>` : n}
        ${this.error ? r`<p class="error" role="alert">${this.t("failed")}</p>` : n}
        ${this.busy ? r`<p role="status">${this.t("loading")}</p>` : n}
        ${this.aiPending ? r`<button @click=${() => {
      this.hass.callWS({ type: "basketiq/edit", operation: "cancel_ai", data: {} });
    }}>${this.t("cancel_ai")}</button>` : n}
        ${!this.busy || this.result ? this.content() : n}
        ${t ? r`<div class="actions">
          <button ?disabled=${!this.offset || this.busy} @click=${() => {
      this.offset -= 25, this.load();
    }}>${this.t("previous")}</button>
          <button ?disabled=${!Array.isArray(this.result) || this.result.length < 25 || this.busy} @click=${() => {
      this.offset += 25, this.load();
    }}>${this.t("next")}</button>
        </div>` : n}
      </main>`;
  }
}
customElements.define("basketiq-panel", jt);
