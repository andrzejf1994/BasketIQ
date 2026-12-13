const j = globalThis, T = j.ShadowRoot && (j.ShadyCSS === void 0 || j.ShadyCSS.nativeShadow) && "adoptedStyleSheets" in Document.prototype && "replace" in CSSStyleSheet.prototype, M = /* @__PURE__ */ Symbol(), I = /* @__PURE__ */ new WeakMap();
let X = class {
  constructor(t, e, i) {
    if (this._$cssResult$ = !0, i !== M) throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");
    this.cssText = t, this.t = e;
  }
  get styleSheet() {
    let t = this.o;
    const e = this.t;
    if (T && t === void 0) {
      const i = e !== void 0 && e.length === 1;
      i && (t = I.get(e)), t === void 0 && ((this.o = t = new CSSStyleSheet()).replaceSync(this.cssText), i && I.set(e, t));
    }
    return t;
  }
  toString() {
    return this.cssText;
  }
};
const rt = (r) => new X(typeof r == "string" ? r : r + "", void 0, M), nt = (r, ...t) => {
  const e = r.length === 1 ? r[0] : t.reduce((i, s, a) => i + ((o) => {
    if (o._$cssResult$ === !0) return o.cssText;
    if (typeof o == "number") return o;
    throw Error("Value passed to 'css' function must be a 'css' function result: " + o + ". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.");
  })(s) + r[a + 1], r[0]);
  return new X(e, r, M);
}, ot = (r, t) => {
  if (T) r.adoptedStyleSheets = t.map((e) => e instanceof CSSStyleSheet ? e : e.styleSheet);
  else for (const e of t) {
    const i = document.createElement("style"), s = j.litNonce;
    s !== void 0 && i.setAttribute("nonce", s), i.textContent = e.cssText, r.appendChild(i);
  }
}, L = T ? (r) => r : (r) => r instanceof CSSStyleSheet ? ((t) => {
  let e = "";
  for (const i of t.cssRules) e += i.cssText;
  return rt(e);
})(r) : r;
const { is: ct, defineProperty: lt, getOwnPropertyDescriptor: ut, getOwnPropertyNames: dt, getOwnPropertySymbols: ht, getPrototypeOf: pt } = Object, R = globalThis, B = R.trustedTypes, mt = B ? B.emptyScript : "", yt = R.reactiveElementPolyfillSupport, z = (r, t) => r, N = { toAttribute(r, t) {
  switch (t) {
    case Boolean:
      r = r ? mt : null;
      break;
    case Object:
    case Array:
      r = r == null ? r : JSON.stringify(r);
  }
  return r;
}, fromAttribute(r, t) {
  let e = r;
  switch (t) {
    case Boolean:
      e = r !== null;
      break;
    case Number:
      e = r === null ? null : Number(r);
      break;
    case Object:
    case Array:
      try {
        e = JSON.parse(r);
      } catch {
        e = null;
      }
  }
  return e;
} }, tt = (r, t) => !ct(r, t), F = { attribute: !0, type: String, converter: N, reflect: !1, useDefault: !1, hasChanged: tt };
Symbol.metadata ??= /* @__PURE__ */ Symbol("metadata"), R.litPropertyMetadata ??= /* @__PURE__ */ new WeakMap();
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
    }, set(o) {
      this[e] = o;
    } };
    return { get: s, set(o) {
      const u = s?.call(this);
      a?.call(this, o), this.requestUpdate(t, u, i);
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
      const a = i.getPropertyOptions(s), o = typeof a.converter == "function" ? { fromAttribute: a.converter } : a.converter?.fromAttribute !== void 0 ? a.converter : N;
      this._$Em = s;
      const u = o.fromAttribute(e, a.type);
      this[s] = u ?? this._$Ej?.get(s) ?? u, this._$Em = null;
    }
  }
  requestUpdate(t, e, i, s = !1, a) {
    if (t !== void 0) {
      const o = this.constructor;
      if (s === !1 && (a = this[t]), i ??= o.getPropertyOptions(t), !((i.hasChanged ?? tt)(a, e) || i.useDefault && i.reflect && a === this._$Ej?.get(t) && !this.hasAttribute(o._$Eu(t, i)))) return;
      this.C(t, e, i);
    }
    this.isUpdatePending === !1 && (this._$ES = this._$EP());
  }
  C(t, e, { useDefault: i, reflect: s, wrapped: a }, o) {
    i && !(this._$Ej ??= /* @__PURE__ */ new Map()).has(t) && (this._$Ej.set(t, o ?? e ?? this[t]), a !== !0 || o !== void 0) || (this._$AL.has(t) || (this.hasUpdated || i || (e = void 0), this._$AL.set(t, e)), s === !0 && this._$Em !== t && (this._$Eq ??= /* @__PURE__ */ new Set()).add(t));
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
        const { wrapped: o } = a, u = this[s];
        o !== !0 || this._$AL.has(s) || u === void 0 || this.C(s, void 0, a, u);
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
_.elementStyles = [], _.shadowRootOptions = { mode: "open" }, _[z("elementProperties")] = /* @__PURE__ */ new Map(), _[z("finalized")] = /* @__PURE__ */ new Map(), yt?.({ ReactiveElement: _ }), (R.reactiveElementVersions ??= []).push("2.1.2");
const U = globalThis, K = (r) => r, C = U.trustedTypes, Z = C ? C.createPolicy("lit-html", { createHTML: (r) => r }) : void 0, et = "$lit$", g = `lit$${Math.random().toFixed(9).slice(2)}$`, it = "?" + g, gt = `<${it}>`, b = document, A = () => b.createComment(""), S = (r) => r === null || typeof r != "object" && typeof r != "function", H = Array.isArray, $t = (r) => H(r) || typeof r?.[Symbol.iterator] == "function", D = `[ 	
\f\r]`, k = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, V = /-->/g, J = />/g, $ = RegExp(`>|${D}(?:([^\\s"'>=/]+)(${D}*=${D}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`, "g"), Q = /'/g, G = /"/g, st = /^(?:script|style|textarea|title)$/i, ft = (r) => (t, ...e) => ({ _$litType$: r, strings: t, values: e }), n = ft(1), v = /* @__PURE__ */ Symbol.for("lit-noChange"), c = /* @__PURE__ */ Symbol.for("lit-nothing"), Y = /* @__PURE__ */ new WeakMap(), f = b.createTreeWalker(b, 129);
function at(r, t) {
  if (!H(r) || !r.hasOwnProperty("raw")) throw Error("invalid template strings array");
  return Z !== void 0 ? Z.createHTML(t) : t;
}
const bt = (r, t) => {
  const e = r.length - 1, i = [];
  let s, a = t === 2 ? "<svg>" : t === 3 ? "<math>" : "", o = k;
  for (let u = 0; u < e; u++) {
    const l = r[u];
    let h, p, d = -1, m = 0;
    for (; m < l.length && (o.lastIndex = m, p = o.exec(l), p !== null); ) m = o.lastIndex, o === k ? p[1] === "!--" ? o = V : p[1] !== void 0 ? o = J : p[2] !== void 0 ? (st.test(p[2]) && (s = RegExp("</" + p[2], "g")), o = $) : p[3] !== void 0 && (o = $) : o === $ ? p[0] === ">" ? (o = s ?? k, d = -1) : p[1] === void 0 ? d = -2 : (d = o.lastIndex - p[2].length, h = p[1], o = p[3] === void 0 ? $ : p[3] === '"' ? G : Q) : o === G || o === Q ? o = $ : o === V || o === J ? o = k : (o = $, s = void 0);
    const y = o === $ && r[u + 1].startsWith("/>") ? " " : "";
    a += o === k ? l + gt : d >= 0 ? (i.push(h), l.slice(0, d) + et + l.slice(d) + g + y) : l + g + (d === -2 ? u : y);
  }
  return [at(r, a + (r[e] || "<?>") + (t === 2 ? "</svg>" : t === 3 ? "</math>" : "")), i];
};
class P {
  constructor({ strings: t, _$litType$: e }, i) {
    let s;
    this.parts = [];
    let a = 0, o = 0;
    const u = t.length - 1, l = this.parts, [h, p] = bt(t, e);
    if (this.el = P.createElement(h, i), f.currentNode = this.el.content, e === 2 || e === 3) {
      const d = this.el.content.firstChild;
      d.replaceWith(...d.childNodes);
    }
    for (; (s = f.nextNode()) !== null && l.length < u; ) {
      if (s.nodeType === 1) {
        if (s.hasAttributes()) for (const d of s.getAttributeNames()) if (d.endsWith(et)) {
          const m = p[o++], y = s.getAttribute(d).split(g), q = /([.?@])?(.*)/.exec(m);
          l.push({ type: 1, index: a, name: q[2], strings: y, ctor: q[1] === "." ? vt : q[1] === "?" ? wt : q[1] === "@" ? kt : O }), s.removeAttribute(d);
        } else d.startsWith(g) && (l.push({ type: 6, index: a }), s.removeAttribute(d));
        if (st.test(s.tagName)) {
          const d = s.textContent.split(g), m = d.length - 1;
          if (m > 0) {
            s.textContent = C ? C.emptyScript : "";
            for (let y = 0; y < m; y++) s.append(d[y], A()), f.nextNode(), l.push({ type: 2, index: ++a });
            s.append(d[m], A());
          }
        }
      } else if (s.nodeType === 8) if (s.data === it) l.push({ type: 2, index: a });
      else {
        let d = -1;
        for (; (d = s.data.indexOf(g, d + 1)) !== -1; ) l.push({ type: 7, index: a }), d += g.length - 1;
      }
      a++;
    }
  }
  static createElement(t, e) {
    const i = b.createElement("template");
    return i.innerHTML = t, i;
  }
}
function w(r, t, e = r, i) {
  if (t === v) return t;
  let s = i !== void 0 ? e._$Co?.[i] : e._$Cl;
  const a = S(t) ? void 0 : t._$litDirective$;
  return s?.constructor !== a && (s?._$AO?.(!1), a === void 0 ? s = void 0 : (s = new a(r), s._$AT(r, e, i)), i !== void 0 ? (e._$Co ??= [])[i] = s : e._$Cl = s), s !== void 0 && (t = w(r, s._$AS(r, t.values), s, i)), t;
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
    f.currentNode = s;
    let a = f.nextNode(), o = 0, u = 0, l = i[0];
    for (; l !== void 0; ) {
      if (o === l.index) {
        let h;
        l.type === 2 ? h = new E(a, a.nextSibling, this, t) : l.type === 1 ? h = new l.ctor(a, l.name, l.strings, this, t) : l.type === 6 && (h = new zt(a, this, t)), this._$AV.push(h), l = i[++u];
      }
      o !== l?.index && (a = f.nextNode(), o++);
    }
    return f.currentNode = b, s;
  }
  p(t) {
    let e = 0;
    for (const i of this._$AV) i !== void 0 && (i.strings !== void 0 ? (i._$AI(t, i, e), e += i.strings.length - 2) : i._$AI(t[e])), e++;
  }
}
class E {
  get _$AU() {
    return this._$AM?._$AU ?? this._$Cv;
  }
  constructor(t, e, i, s) {
    this.type = 2, this._$AH = c, this._$AN = void 0, this._$AA = t, this._$AB = e, this._$AM = i, this.options = s, this._$Cv = s?.isConnected ?? !0;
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
    t = w(this, t, e), S(t) ? t === c || t == null || t === "" ? (this._$AH !== c && this._$AR(), this._$AH = c) : t !== this._$AH && t !== v && this._(t) : t._$litType$ !== void 0 ? this.$(t) : t.nodeType !== void 0 ? this.T(t) : $t(t) ? this.k(t) : this._(t);
  }
  O(t) {
    return this._$AA.parentNode.insertBefore(t, this._$AB);
  }
  T(t) {
    this._$AH !== t && (this._$AR(), this._$AH = this.O(t));
  }
  _(t) {
    this._$AH !== c && S(this._$AH) ? this._$AA.nextSibling.data = t : this.T(b.createTextNode(t)), this._$AH = t;
  }
  $(t) {
    const { values: e, _$litType$: i } = t, s = typeof i == "number" ? this._$AC(t) : (i.el === void 0 && (i.el = P.createElement(at(i.h, i.h[0]), this.options)), i);
    if (this._$AH?._$AD === s) this._$AH.p(e);
    else {
      const a = new _t(s, this), o = a.u(this.options);
      a.p(e), this.T(o), this._$AH = a;
    }
  }
  _$AC(t) {
    let e = Y.get(t.strings);
    return e === void 0 && Y.set(t.strings, e = new P(t)), e;
  }
  k(t) {
    H(this._$AH) || (this._$AH = [], this._$AR());
    const e = this._$AH;
    let i, s = 0;
    for (const a of t) s === e.length ? e.push(i = new E(this.O(A()), this.O(A()), this, this.options)) : i = e[s], i._$AI(a), s++;
    s < e.length && (this._$AR(i && i._$AB.nextSibling, s), e.length = s);
  }
  _$AR(t = this._$AA.nextSibling, e) {
    for (this._$AP?.(!1, !0, e); t !== this._$AB; ) {
      const i = K(t).nextSibling;
      K(t).remove(), t = i;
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
    this.type = 1, this._$AH = c, this._$AN = void 0, this.element = t, this.name = e, this._$AM = s, this.options = a, i.length > 2 || i[0] !== "" || i[1] !== "" ? (this._$AH = Array(i.length - 1).fill(new String()), this.strings = i) : this._$AH = c;
  }
  _$AI(t, e = this, i, s) {
    const a = this.strings;
    let o = !1;
    if (a === void 0) t = w(this, t, e, 0), o = !S(t) || t !== this._$AH && t !== v, o && (this._$AH = t);
    else {
      const u = t;
      let l, h;
      for (t = a[0], l = 0; l < a.length - 1; l++) h = w(this, u[i + l], e, l), h === v && (h = this._$AH[l]), o ||= !S(h) || h !== this._$AH[l], h === c ? t = c : t !== c && (t += (h ?? "") + a[l + 1]), this._$AH[l] = h;
    }
    o && !s && this.j(t);
  }
  j(t) {
    t === c ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, t ?? "");
  }
}
class vt extends O {
  constructor() {
    super(...arguments), this.type = 3;
  }
  j(t) {
    this.element[this.name] = t === c ? void 0 : t;
  }
}
class wt extends O {
  constructor() {
    super(...arguments), this.type = 4;
  }
  j(t) {
    this.element.toggleAttribute(this.name, !!t && t !== c);
  }
}
class kt extends O {
  constructor(t, e, i, s, a) {
    super(t, e, i, s, a), this.type = 5;
  }
  _$AI(t, e = this) {
    if ((t = w(this, t, e, 0) ?? c) === v) return;
    const i = this._$AH, s = t === c && i !== c || t.capture !== i.capture || t.once !== i.once || t.passive !== i.passive, a = t !== c && (i === c || s);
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
const xt = U.litHtmlPolyfillSupport;
xt?.(P, E), (U.litHtmlVersions ??= []).push("3.3.3");
const At = (r, t, e) => {
  const i = e?.renderBefore ?? t;
  let s = i._$litPart$;
  if (s === void 0) {
    const a = e?.renderBefore ?? null;
    i._$litPart$ = s = new E(t.insertBefore(A(), a), a, void 0, e ?? {});
  }
  return s._$AI(r), s;
};
const W = globalThis;
class x extends _ {
  constructor() {
    super(...arguments), this.renderOptions = { host: this }, this._$Do = void 0;
  }
  createRenderRoot() {
    const t = super.createRenderRoot();
    return this.renderOptions.renderBefore ??= t.firstChild, t;
  }
  update(t) {
    const e = this.render();
    this.hasUpdated || (this.renderOptions.isConnected = this.isConnected), super.update(t), this._$Do = At(e, this.renderRoot, this.renderOptions);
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
x._$litElement$ = !0, x.finalized = !0, W.litElementHydrateSupport?.({ LitElement: x });
const St = W.litElementPolyfillSupport;
St?.({ LitElement: x });
(W.litElementVersions ??= []).push("4.2.2");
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
], Et = {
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
class qt extends x {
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
    aiPending: { state: !0 }
  };
  narrow = !1;
  filters = {};
  sort = "newest";
  month = "";
  request = 0;
  constructor() {
    super(), this.view = "overview", this.result = null, this.directory = {}, this.busy = !1, this.error = !1, this.detail = null, this.editor = null, this.offset = 0, this.account = "", this.aiResult = null, this.indexResult = [], this.effective = null, this.manualLines = 1, this.notificationSettings = {}, this.aiPending = !1, this.checked = /* @__PURE__ */ new Set(), this.mappingHistory = [];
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
    return Et[t]?.[this.hass?.language?.startsWith("pl") ? 1 : 0] ?? t.replaceAll("_", " ");
  }
  firstUpdated() {
    this.load();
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
      }
      if (i === "rules") {
        const a = await this.hass.callWS({ type: "basketiq/query", view: "notification_settings" });
        t === this.request && (this.notificationSettings = a);
      }
      if (i === "mapping") {
        const a = await this.hass.callWS({ type: "basketiq/query", view: "mapping_history" });
        t === this.request && (this.mappingHistory = a);
      }
    } catch {
      t === this.request && (this.error = !0);
    } finally {
      t === this.request && (this.busy = !1);
    }
  }
  navigate(t) {
    this.view = t, this.detail = this.editor = this.aiResult = this.effective = null, this.offset = 0, this.filters = {}, this.checked = /* @__PURE__ */ new Set(), this.result = null, this.load();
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
    return t.length ? n`<div class="table"><table><thead><tr>
      ${i?.select ? n`<th scope="col">${this.t("selected")}</th>` : c}
      ${e.map((s) => n`<th scope="col">${this.t(s)}</th>`)}
      ${i?.action ? n`<th scope="col">${this.t(i.action)}</th>` : c}
      </tr></thead><tbody>${t.map((s) => n`<tr>
      ${i?.select ? n`<td>${i.select(s) ? n`<input type="checkbox"
        aria-label=${`${this.t("selected")} ${s.name ?? ""}`}
        .checked=${this.checked.has(i.select(s))} @change=${(a) => {
      const o = i.select(s), u = new Set(this.checked);
      a.target.checked ? u.add(o) : u.delete(o), this.checked = u;
    }}>` : c}</td>` : c}
      ${e.map((a) => n`<td>${this.value(s[a], a, i?.money ? String(s.currency || "") : void 0)}</td>`)}
      ${i?.action ? n`<td><button @click=${() => i.run(s)}>${this.t(i.action)}</button></td>` : c}
      </tr>`)}</tbody></table></div>` : n`<p>${this.t("empty")}</p>`;
  }
  select(t, e, i = "", s = !0) {
    return n`<label>${this.t(t.replace(/\d+$/, ""))}<select name=${t} .value=${i} ?required=${!s}>
      ${s ? n`<option value="">${this.t("any")}</option>` : c}
      ${e.map((a) => n`<option .value=${String(a.id)} ?selected=${i === a.id}>${a.name}</option>`)}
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
    return n`<form @submit=${(i) => {
      const { sort: s, ...a } = this.formData(i);
      this.sort = s || "newest", this.filters = Object.fromEntries(Object.entries(a).filter(([, o]) => o !== "").map(([o, u]) => [o, ["minimum", "maximum"].includes(o) ? Number(u) : u])), this.offset = 0, this.editor = null, this.checked = /* @__PURE__ */ new Set(), this.load();
    }}>
      <label>${this.t("search")}<input name="search" .value=${e} maxlength="191"></label>
      ${["start", "end"].map((i) => n`<label>${this.t(i)}<input name=${i} type="date" .value=${String(this.filters[i] ?? "")}></label>`)}
      ${this.select("account", t.accounts ?? [], String(this.filters.account ?? ""))}
      ${this.select("retailer", [...new Set((t.accounts ?? []).map((i) => i.retailer))].map((i) => ({ id: i, name: i })), String(this.filters.retailer ?? ""))}
      ${this.select("member", t.members ?? [], String(this.filters.member ?? ""))}
      ${this.select("category", t.categories ?? [], String(this.filters.category ?? ""))}
      ${this.select("product", t.products ?? [], String(this.filters.product ?? ""))}
      ${this.select("equivalent", t.groups ?? [], String(this.filters.equivalent ?? ""))}
      ${this.view === "receipts" ? n`${["minimum", "maximum"].map((i) => n`<label>${this.t(i)}
        <input type="number" step="1" name=${i} .value=${String(this.filters[i] ?? "")}></label>`)}
        ${this.select("sort", this.choices(["newest", "oldest", "highest"]), this.sort, !1)}` : c}
      <button class="primary">${this.t("search")}</button>
    </form>`;
  }
  async receipt(t) {
    this.error = !1;
    try {
      this.detail = await this.hass.callWS({ type: "basketiq/query", view: "receipt", account: t.account, external: t.external });
    } catch {
      this.error = !0;
    }
  }
  catalogEditor(t) {
    const e = this.editor?.kind === t ? this.editor : null;
    return n`<form @submit=${(i) => {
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
      ${t === "category" ? n`${this.select("parent", this.directory.categories ?? [], String(e?.parent ?? ""))}
        <label>${this.t("archived")}<input name="archived" type="checkbox" .checked=${!!e?.archived}></label>` : c}
      ${t === "product" ? n`${this.select("category", this.directory.categories ?? [], String(e?.category ?? ""))}
        ${this.select("equivalent", this.directory.groups ?? [], String(e?.equivalent ?? ""))}` : c}
      <button class="primary">${this.t(e ? "save" : "create")}</button>
      ${e ? n`<button type="button" @click=${() => {
      this.editor = null;
    }}>${this.t("close")}</button>` : c}
    </form>`;
  }
  mapping(t) {
    return n`
      ${this.view === "mapping" ? n`<details><summary>${this.t("history")}</summary>
        ${this.table(this.mappingHistory.map((e) => ({ ...e, previous_mapping: e.previous })), ["stamp", "assignment", "previous_mapping", "current"], { action: "undo", run: (e) => {
      this.edit("undo", { change: e.id });
    } })}
      </details>` : c}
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
      this.editor = { ...e, kind: "assignment" }, this.aiResult = null;
    } })}
      ${this.checked.size ? n`<form @submit=${(e) => {
      const { product: i } = this.formData(e);
      this.edit("assign", { assignments: [...this.checked].map((s) => ({ scope: "item", target: s, canonical: i })) });
    }}>
        ${this.select("product", this.directory.products ?? [], "", !1)}
        <button class="primary">${this.t("bulk_mapping")} (${this.checked.size})</button>
      </form>` : c}
      ${this.editor?.kind === "assignment" ? n`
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
        ${this.editor.product ? n`<details><summary>${this.t("package")}</summary>
          <form @submit=${(e) => {
      const i = this.formData(e);
      this.edit("package", { ...i, count: Number(i.count), product: this.editor?.product });
    }}>
            <label>${this.t("size")}<input name="size" required></label>
            ${this.select("unit", this.choices(["g", "kg", "ml", "l", "piece"]), "ml", !1)}
            <label>${this.t("count")}<input type="number" name="count" min="1" max="1000" value="1" required></label>
            <button>${this.t("save")}</button>
          </form>
        </details>` : c}
        ${Object.keys(this.hass.states).some((e) => e.startsWith("ai_task.")) ? n`
          <details><summary>${this.t("ai_classify")}</summary><p>${this.t("ai_notice")}</p>
          <form @submit=${async (e) => {
      const i = this.formData(e);
      this.aiResult = await this.edit("classify", { entity: i.ai, item: this.editor?.sample_item }, !1) ?? null;
    }}>
            ${this.select("ai", Object.keys(this.hass.states).filter((e) => e.startsWith("ai_task.")).map((e) => ({ id: e, name: e })), "", !1)}
            <button>${this.t("ai_classify")}</button>
          </form>
          ${this.aiResult ? this.table([this.aiResult], ["normalized_name", "category", "group", "model_confidence", "explanation"]) : c}
          </details>` : c}` : c}`;
  }
  budget(t) {
    return n`<form @submit=${(e) => {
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
      ${["name", "currency", "target"].map((e) => n`<label>${this.t(e)}<input name=${e} .value=${String(this.editor?.[e] ?? "")} ?required=${e !== "target"}></label>`)}
      ${this.select("scope", this.choices(["household", "category", "equivalent", "product", "member", "retailer"]), String(this.editor?.scope ?? "household"), !1)}
      <label>${this.t("period")}<input type="month" name="period" .value=${String(this.editor?.period ?? "")}></label>
      <label>${this.t("amount_minor")}<input name="amount" type="number" min="1" .value=${String(this.editor?.amount ?? "")} required></label>
      <label>${this.t("threshold")}<input name="threshold" type="number" min="1" max="100" .value=${String(this.editor?.threshold ?? 80)} required></label>
      <button class="primary">${this.t("save")}</button>
    </form>`;
  }
  imageForm() {
    const t = Object.keys(this.hass.states).filter((e) => e.startsWith("ai_task."));
    return t.length ? n`<details><summary>${this.t("receipt_image")}</summary><p>${this.t("image_notice")}</p>
      <form @submit=${async (e) => {
      const { ai: i, source: s } = this.formData(e);
      this.aiResult = await this.edit("receipt_image", { entity: i, source: s }, !1) ?? null;
    }}>
        ${this.select("ai", t.map((e) => ({ id: e, name: e })), "", !1)}
        <label>${this.t("source")}<input name="source" placeholder="media-source://media_source/local/receipt.jpg" maxlength="512" required></label>
        <button>${this.t("receipt_image")}</button>
      </form>
      ${this.aiResult?.draft ? n`
        ${this.aiResult.valid ? c : n`<p class="error">${this.t("correct_draft")}</p>`}
        <form @submit=${(e) => {
      this.edit("import", { ...this.formData(e), format: "json" }).then(() => {
        this.error || (this.aiResult = null);
      });
    }}>
          <label>${this.t("review_receipt")}<textarea name="source" rows="10" maxlength="500000" required .value=${String(this.aiResult.draft)}></textarea></label>
          <button>${this.t("import")}</button>
        </form>` : c}
    </details>` : c;
  }
  manualForm() {
    return n`<details><summary>${this.t("manual_receipt")}</summary><form @submit=${(t) => {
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
      ${Array.from({ length: this.manualLines }, (t, e) => n`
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
    return n`<details><summary>${this.t("import")}</summary>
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
    return n`<details><summary>${this.t("todo_complete")}</summary>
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
    const t = Object.keys(this.hass.states).filter((s) => s.startsWith("notify.")), e = [
      "budget_threshold",
      "budget_exceeded",
      "predicted_overspending",
      "unmapped_product",
      "restricted_purchase",
      "auth_failure",
      "sync_failure",
      "expiring_coupon",
      "new_receipt",
      "new_coupon"
    ], i = this.notificationSettings;
    return n`<details><summary>${this.t("notifications")}</summary><form @submit=${(s) => {
      const a = this.formData(s);
      this.edit("notification_settings", {
        entity: a.notify_entity,
        cooldown: Number(a.cooldown),
        quiet_start: a.quiet_start,
        quiet_end: a.quiet_end,
        snooze_until: a.snooze_until,
        kinds: e.filter((o) => a[o] === "on")
      });
    }}>
        ${this.select("notify_entity", t.map((s) => ({ id: s, name: s })), String(i.entity ?? ""))}
        <label>${this.t("cooldown")}<input type="number" min="0" max="1440" name="cooldown" .value=${String(i.cooldown ?? 0)} required></label>
        ${["quiet_start", "quiet_end"].map((s) => n`<label>${this.t(s)}<input type="time" name=${s} .value=${String(i[s] ?? "")}></label>`)}
        <label>${this.t("snooze_until")}<input type="date" name="snooze_until" .value=${String(i.snooze_until ?? "")}></label>
        <fieldset><legend>${this.t("notifications")}</legend>${e.map((s) => n`<label>${this.t(s)}
          <input type="checkbox" name=${s} .checked=${(i.kinds ?? []).includes(s)}></label>`)}</fieldset>
        <button class="primary">${this.t("save")}</button>
      </form></details>`;
  }
  couponFilter() {
    return n`<details><summary>${this.t("coupon_auto")}</summary><p>${this.t("coupon_auto_note")}</p>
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
      ${Object.entries({ product: "products", group: "groups", category: "categories" }).map(([t, e]) => n`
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
    return t.length ? n`<details><summary>${this.t("ai_analysis")}</summary><p>${this.t("ai_analysis_notice")}</p>
      <form @submit=${async (e) => {
      const { ai: i, period: s } = this.formData(e);
      this.aiResult = await this.edit("explain", { entity: i, period: s }, !1) ?? null;
    }}>
        ${this.select("ai", t.map((e) => ({ id: e, name: e })), "", !1)}
        ${this.select("period", this.choices(["week", "month"]), "week", !1)}
        <button>${this.t("ai_analysis")}</button>
      </form>
      ${this.aiResult?.explanation ? n`<p>${this.aiResult.explanation}</p>` : c}
      ${this.aiResult?.facts ? this.table(
      this.aiResult.facts.comparison ?? [],
      ["currency", "previous_period", "current", "change_percent"],
      { money: !0, run: () => {
      } }
    ) : c}
    </details>` : c;
  }
  content() {
    const t = Array.isArray(this.result) ? this.result : [], e = this.result;
    switch (this.view) {
      case "overview":
      case "analytics":
        return n`
          ${this.table(e?.currency_totals ?? [], ["currency", "actual_paid", "known_savings", "receipts", "average_basket", "median_basket", "incomplete"], { money: !0, run: () => {
        } })}
          ${this.table(e?.expenditure ?? [], ["currency", "product_expenditure", "analyzed_expenditure", "excluded_expenditure", "returns", "unknown_lines"], { money: !0, run: () => {
        } })}
          ${this.table(e?.reconciliation ?? [], ["currency", "reconciled", "unreconciled"])}
          ${this.view === "analytics" ? this.aiAnalysis() : c}
          ${this.view === "analytics" ? n`<h3>${this.t("comparison")}</h3>
            ${this.table(e?.comparison ?? [], ["currency", "reference_start", "reference_end", "previous_period", "current", "change_percent"], { money: !0, run: () => {
        } })}` : c}
          ${this.view === "analytics" ? ["daily", "weekly", "monthly", "annual"].map((i) => n`
            <details><summary>${this.t(i)}</summary>${this.table(e?.[i] ?? [], ["period", "currency", "actual_paid", "receipts"], { money: !0, run: () => {
        } })}</details>`) : c}
          ${this.view === "analytics" ? ["category", "retailer", "member", "product", "adjustments"].map((i) => n`
            <h3>${this.t(i)}</h3>${this.table(e?.[i] ?? [], [i === "adjustments" ? "kind" : "target", "currency", "amount"], { money: !0, run: () => {
        } })}`) : c}`;
      case "receipts":
        return this.detail ? n`<section><button @click=${() => {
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
        ) : c}
          ${this.detail.complete ? c : n`<button @click=${async () => {
          const i = this.detail;
          await this.edit("retry_receipt", { account: i.account, external: i.external }, !1), this.error || await this.receipt(i);
        }}>${this.t("retry")}</button>`}
          ${this.table((this.detail.items ?? []).map((i) => ({ ...i, currency: this.detail?.currency })), ["name", "quantity", "unit", "price", "total", "refund"], { money: !0, action: "effective_rule", run: (i) => {
          this.editor = i, this.effective = null;
        } })}
          ${this.editor?.id ? n`<form @submit=${async (i) => {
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
          </form>` : c}
          ${this.effective ? this.table([this.effective], ["purpose", "included", "scope", "target"]) : c}
          ${this.table(this.detail.adjustments ?? [], ["kind", "name", "amount"])}
          ${this.detail.document_text ? n`<details><summary>${this.t("document_text")}</summary><pre>${this.detail.document_text}</pre></details>` : c}</section>` : n`${this.manualForm()}${this.importForm()}${this.imageForm()}${this.table(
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
        return n`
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
        return n`${this.couponFilter()}
        ${this.table(t, ["title", "status", "start", "end", "kind"], { action: "coupon_link", run: (i) => {
          this.editor = i;
        } })}
        ${this.editor ? n`<section><h3>${this.editor.title}</h3>
          ${this.table(this.editor.matches ?? [], ["scope", "target"], {
          action: "remove",
          run: (i) => {
            this.edit("coupon_link", { coupon: this.editor?.id, scope: i.scope, target: i.target, enabled: !1 });
          }
        })}
          ${Object.entries({ product: "products", group: "groups", category: "categories" }).map(([i, s]) => n`
            <form @submit=${(a) => {
          const o = this.formData(a);
          this.edit("coupon_link", { coupon: this.editor?.id, scope: i, target: o[i], enabled: !0 });
        }}>
              ${this.select(i, this.directory[s] ?? [], "", !1)}<button>${this.t("coupon_link")}</button>
            </form>`)}
        </section>` : c}`;
      case "loyalty":
        return e ? this.table([e], ["card", "balance"]) : n`<p>${this.t("empty")}</p>`;
      case "prices":
        return n`<h3>${this.t("historical_prices")}</h3>
        ${this.table(
          t,
          ["name", "retailer", "currency", "unit", "last_observed", "last", "min", "max", "median", "average", "change_percent", "observations"],
          { money: !0, action: "history_price", run: (i) => {
            this.editor = i;
          } }
        )}
        ${this.editor?.history ? this.table(
          this.editor.history.map((i) => ({ ...i, currency: this.editor?.currency })),
          ["date", "price"],
          { money: !0, run: () => {
          } }
        ) : c}
        <h3>${this.t("price_index")}</h3><p>${this.t("index_note")}</p>
        ${this.table(this.indexResult, ["currency", "reference_start", "reference_end", "index", "coverage_percent", "reference_products", "comparable"])}`;
      case "budgets":
        return this.budget(t);
      case "predictions":
        return n`<p>${this.t("model")}</p>
        ${this.table(
          t,
          ["name", "unit", "last_purchase", "last_quantity", "typical_interval_days", "daily_consumption_estimate", "next_purchase", "suggested_quantity", "status", "confidence", "purchase_days"],
          { action: "stock_override", run: (i) => {
            this.editor = i;
          } }
        )}
        ${this.editor?.group ? n`<form @submit=${(i) => {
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
        </form>` : c}`;
      case "suggestions":
        return n`${this.automationForm()}<button class="primary" @click=${() => {
          this.edit("generate", {});
        }}>${this.t("generate")}</button>
        ${this.table(t, ["name", "quantity", "unit", "predicted", "status", "confidence"], { action: "edit", select: (i) => ["pending", "accepted", "snoozed"].includes(String(i.status)) ? String(i.id) : void 0, run: (i) => {
          this.editor = i;
        } })}
        ${this.checked.size ? n`<form @submit=${(i) => {
          const { status: s } = this.formData(i);
          this.edit("suggestions", { keys: [...this.checked], status: s });
        }}>
          ${this.select("status", this.choices(["accepted", "rejected", "added"]), "accepted", !1)}
          <button class="primary">${this.t("bulk_shopping")} (${this.checked.size})</button>
        </form>` : c}
        ${this.editor?.coupons ? n`<h3>${this.t("applicable_coupons")}</h3>
          ${this.table(this.editor.coupons, ["title", "retailer", "status", "start", "end"])}` : c}
        ${this.editor && ["pending", "accepted", "snoozed"].includes(String(this.editor.status)) ? n`
          <form @submit=${(i) => {
          const s = this.formData(i);
          this.edit("suggestions", { keys: [this.editor?.id], name: s.name, quantity: s.quantity, status: s.status, ...s.snooze ? { snooze: s.snooze } : {} });
        }}>
            <label>${this.t("name")}<input name="name" required maxlength="191" .value=${String(this.editor.name)}></label>
            <label>${this.t("quantity")}<input name="quantity" required .value=${String(this.editor.quantity)}></label>
            ${this.select("status", this.choices(["added", "accepted", "rejected", "snoozed"]), "added", !1)}
            <label>${this.t("snoozed")}<input name="snooze" type="date"></label>
            <button class="primary">${this.t("save")}</button>
          </form>` : c}`;
      case "settings":
        return n`${this.notificationForm()}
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
    return n`<header><ha-menu-button .hass=${this.hass} .narrow=${this.narrow}></ha-menu-button><h1>BasketIQ</h1></header>
      <nav aria-label="BasketIQ">${Pt.map((e) => n`<button aria-current=${this.view === e ? "page" : "false"} @click=${() => this.navigate(e)}>${this.t(e)}</button>`)}</nav>
      <main aria-busy=${this.busy}>
        <div class="actions"><h2>${this.t(this.view)}</h2><button @click=${() => {
      this.load();
    }} ?disabled=${this.busy}>${this.t("refresh")}</button></div>
        ${["receipts", "products", "mapping", "prices", "analytics", "predictions"].includes(this.view) && !this.detail ? this.filtersForm() : c}
        ${["coupons", "loyalty"].includes(this.view) ? n`<form @change=${(e) => {
      this.account = e.target.value, this.offset = 0, this.load();
    }}>${this.select("account", this.directory.accounts ?? [], this.account, !1)}</form>` : c}
        ${this.error ? n`<p class="error" role="alert">${this.t("failed")}</p>` : c}
        ${this.busy ? n`<p role="status">${this.t("loading")}</p>` : c}
        ${this.aiPending ? n`<button @click=${() => {
      this.hass.callWS({ type: "basketiq/edit", operation: "cancel_ai", data: {} });
    }}>${this.t("cancel_ai")}</button>` : c}
        ${!this.busy || this.result ? this.content() : c}
        ${t ? n`<div class="actions">
          <button ?disabled=${!this.offset || this.busy} @click=${() => {
      this.offset -= 25, this.load();
    }}>${this.t("previous")}</button>
          <button ?disabled=${!Array.isArray(this.result) || this.result.length < 25 || this.busy} @click=${() => {
      this.offset += 25, this.load();
    }}>${this.t("next")}</button>
        </div>` : c}
      </main>`;
  }
}
customElements.define("basketiq-panel", qt);
