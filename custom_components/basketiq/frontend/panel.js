const L = globalThis, V = L.ShadowRoot && (L.ShadyCSS === void 0 || L.ShadyCSS.nativeShadow) && "adoptedStyleSheets" in Document.prototype && "replace" in CSSStyleSheet.prototype, J = /* @__PURE__ */ Symbol(), at = /* @__PURE__ */ new WeakMap();
let $t = class {
  constructor(t, i, s) {
    if (this._$cssResult$ = !0, s !== J) throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");
    this.cssText = t, this.t = i;
  }
  get styleSheet() {
    let t = this.o;
    const i = this.t;
    if (V && t === void 0) {
      const s = i !== void 0 && i.length === 1;
      s && (t = at.get(i)), t === void 0 && ((this.o = t = new CSSStyleSheet()).replaceSync(this.cssText), s && at.set(i, t));
    }
    return t;
  }
  toString() {
    return this.cssText;
  }
};
const Pt = (e) => new $t(typeof e == "string" ? e : e + "", void 0, J), qt = (e, ...t) => {
  const i = e.length === 1 ? e[0] : t.reduce((s, a, r) => s + ((o) => {
    if (o._$cssResult$ === !0) return o.cssText;
    if (typeof o == "number") return o;
    throw Error("Value passed to 'css' function must be a 'css' function result: " + o + ". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.");
  })(a) + e[r + 1], e[0]);
  return new $t(i, e, J);
}, Dt = (e, t) => {
  if (V) e.adoptedStyleSheets = t.map((i) => i instanceof CSSStyleSheet ? i : i.styleSheet);
  else for (const i of t) {
    const s = document.createElement("style"), a = L.litNonce;
    a !== void 0 && s.setAttribute("nonce", a), s.textContent = i.cssText, e.appendChild(s);
  }
}, nt = V ? (e) => e : (e) => e instanceof CSSStyleSheet ? ((t) => {
  let i = "";
  for (const s of t.cssRules) i += s.cssText;
  return Pt(i);
})(e) : e;
const { is: Ot, defineProperty: Rt, getOwnPropertyDescriptor: Ct, getOwnPropertyNames: Mt, getOwnPropertySymbols: Et, getPrototypeOf: Nt } = Object, I = globalThis, rt = I.trustedTypes, Tt = rt ? rt.emptyScript : "", Lt = I.reactiveElementPolyfillSupport, q = (e, t) => e, K = { toAttribute(e, t) {
  switch (t) {
    case Boolean:
      e = e ? Tt : null;
      break;
    case Object:
    case Array:
      e = e == null ? e : JSON.stringify(e);
  }
  return e;
}, fromAttribute(e, t) {
  let i = e;
  switch (t) {
    case Boolean:
      i = e !== null;
      break;
    case Number:
      i = e === null ? null : Number(e);
      break;
    case Object:
    case Array:
      try {
        i = JSON.parse(e);
      } catch {
        i = null;
      }
  }
  return i;
} }, bt = (e, t) => !Ot(e, t), ot = { attribute: !0, type: String, converter: K, reflect: !1, useDefault: !1, hasChanged: bt };
Symbol.metadata ??= /* @__PURE__ */ Symbol("metadata"), I.litPropertyMetadata ??= /* @__PURE__ */ new WeakMap();
let S = class extends HTMLElement {
  static addInitializer(t) {
    this._$Ei(), (this.l ??= []).push(t);
  }
  static get observedAttributes() {
    return this.finalize(), this._$Eh && [...this._$Eh.keys()];
  }
  static createProperty(t, i = ot) {
    if (i.state && (i.attribute = !1), this._$Ei(), this.prototype.hasOwnProperty(t) && ((i = Object.create(i)).wrapped = !0), this.elementProperties.set(t, i), !i.noAccessor) {
      const s = /* @__PURE__ */ Symbol(), a = this.getPropertyDescriptor(t, s, i);
      a !== void 0 && Rt(this.prototype, t, a);
    }
  }
  static getPropertyDescriptor(t, i, s) {
    const { get: a, set: r } = Ct(this.prototype, t) ?? { get() {
      return this[i];
    }, set(o) {
      this[i] = o;
    } };
    return { get: a, set(o) {
      const c = a?.call(this);
      r?.call(this, o), this.requestUpdate(t, c, s);
    }, configurable: !0, enumerable: !0 };
  }
  static getPropertyOptions(t) {
    return this.elementProperties.get(t) ?? ot;
  }
  static _$Ei() {
    if (this.hasOwnProperty(q("elementProperties"))) return;
    const t = Nt(this);
    t.finalize(), t.l !== void 0 && (this.l = [...t.l]), this.elementProperties = new Map(t.elementProperties);
  }
  static finalize() {
    if (this.hasOwnProperty(q("finalized"))) return;
    if (this.finalized = !0, this._$Ei(), this.hasOwnProperty(q("properties"))) {
      const i = this.properties, s = [...Mt(i), ...Et(i)];
      for (const a of s) this.createProperty(a, i[a]);
    }
    const t = this[Symbol.metadata];
    if (t !== null) {
      const i = litPropertyMetadata.get(t);
      if (i !== void 0) for (const [s, a] of i) this.elementProperties.set(s, a);
    }
    this._$Eh = /* @__PURE__ */ new Map();
    for (const [i, s] of this.elementProperties) {
      const a = this._$Eu(i, s);
      a !== void 0 && this._$Eh.set(a, i);
    }
    this.elementStyles = this.finalizeStyles(this.styles);
  }
  static finalizeStyles(t) {
    const i = [];
    if (Array.isArray(t)) {
      const s = new Set(t.flat(1 / 0).reverse());
      for (const a of s) i.unshift(nt(a));
    } else t !== void 0 && i.push(nt(t));
    return i;
  }
  static _$Eu(t, i) {
    const s = i.attribute;
    return s === !1 ? void 0 : typeof s == "string" ? s : typeof t == "string" ? t.toLowerCase() : void 0;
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
    const t = /* @__PURE__ */ new Map(), i = this.constructor.elementProperties;
    for (const s of i.keys()) this.hasOwnProperty(s) && (t.set(s, this[s]), delete this[s]);
    t.size > 0 && (this._$Ep = t);
  }
  createRenderRoot() {
    const t = this.shadowRoot ?? this.attachShadow(this.constructor.shadowRootOptions);
    return Dt(t, this.constructor.elementStyles), t;
  }
  connectedCallback() {
    this.renderRoot ??= this.createRenderRoot(), this.enableUpdating(!0), this._$EO?.forEach((t) => t.hostConnected?.());
  }
  enableUpdating(t) {
  }
  disconnectedCallback() {
    this._$EO?.forEach((t) => t.hostDisconnected?.());
  }
  attributeChangedCallback(t, i, s) {
    this._$AK(t, s);
  }
  _$ET(t, i) {
    const s = this.constructor.elementProperties.get(t), a = this.constructor._$Eu(t, s);
    if (a !== void 0 && s.reflect === !0) {
      const r = (s.converter?.toAttribute !== void 0 ? s.converter : K).toAttribute(i, s.type);
      this._$Em = t, r == null ? this.removeAttribute(a) : this.setAttribute(a, r), this._$Em = null;
    }
  }
  _$AK(t, i) {
    const s = this.constructor, a = s._$Eh.get(t);
    if (a !== void 0 && this._$Em !== a) {
      const r = s.getPropertyOptions(a), o = typeof r.converter == "function" ? { fromAttribute: r.converter } : r.converter?.fromAttribute !== void 0 ? r.converter : K;
      this._$Em = a;
      const c = o.fromAttribute(i, r.type);
      this[a] = c ?? this._$Ej?.get(a) ?? c, this._$Em = null;
    }
  }
  requestUpdate(t, i, s, a = !1, r) {
    if (t !== void 0) {
      const o = this.constructor;
      if (a === !1 && (r = this[t]), s ??= o.getPropertyOptions(t), !((s.hasChanged ?? bt)(r, i) || s.useDefault && s.reflect && r === this._$Ej?.get(t) && !this.hasAttribute(o._$Eu(t, s)))) return;
      this.C(t, i, s);
    }
    this.isUpdatePending === !1 && (this._$ES = this._$EP());
  }
  C(t, i, { useDefault: s, reflect: a, wrapped: r }, o) {
    s && !(this._$Ej ??= /* @__PURE__ */ new Map()).has(t) && (this._$Ej.set(t, o ?? i ?? this[t]), r !== !0 || o !== void 0) || (this._$AL.has(t) || (this.hasUpdated || s || (i = void 0), this._$AL.set(t, i)), a === !0 && this._$Em !== t && (this._$Eq ??= /* @__PURE__ */ new Set()).add(t));
  }
  async _$EP() {
    this.isUpdatePending = !0;
    try {
      await this._$ES;
    } catch (i) {
      Promise.reject(i);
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
        for (const [a, r] of this._$Ep) this[a] = r;
        this._$Ep = void 0;
      }
      const s = this.constructor.elementProperties;
      if (s.size > 0) for (const [a, r] of s) {
        const { wrapped: o } = r, c = this[a];
        o !== !0 || this._$AL.has(a) || c === void 0 || this.C(a, void 0, r, c);
      }
    }
    let t = !1;
    const i = this._$AL;
    try {
      t = this.shouldUpdate(i), t ? (this.willUpdate(i), this._$EO?.forEach((s) => s.hostUpdate?.()), this.update(i)) : this._$EM();
    } catch (s) {
      throw t = !1, this._$EM(), s;
    }
    t && this._$AE(i);
  }
  willUpdate(t) {
  }
  _$AE(t) {
    this._$EO?.forEach((i) => i.hostUpdated?.()), this.hasUpdated || (this.hasUpdated = !0, this.firstUpdated(t)), this.updated(t);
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
    this._$Eq &&= this._$Eq.forEach((i) => this._$ET(i, this[i])), this._$EM();
  }
  updated(t) {
  }
  firstUpdated(t) {
  }
};
S.elementStyles = [], S.shadowRootOptions = { mode: "open" }, S[q("elementProperties")] = /* @__PURE__ */ new Map(), S[q("finalized")] = /* @__PURE__ */ new Map(), Lt?.({ ReactiveElement: S }), (I.reactiveElementVersions ??= []).push("2.1.2");
const G = globalThis, ct = (e) => e, U = G.trustedTypes, lt = U ? U.createPolicy("lit-html", { createHTML: (e) => e }) : void 0, _t = "$lit$", v = `lit$${Math.random().toFixed(9).slice(2)}$`, vt = "?" + v, Ut = `<${vt}>`, z = document, O = () => z.createComment(""), R = (e) => e === null || typeof e != "object" && typeof e != "function", X = Array.isArray, Ht = (e) => X(e) || typeof e?.[Symbol.iterator] == "function", B = `[ 	
\f\r]`, P = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, dt = /-->/g, ut = />/g, k = RegExp(`>|${B}(?:([^\\s"'>=/]+)(${B}*=${B}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`, "g"), ht = /'/g, pt = /"/g, wt = /^(?:script|style|textarea|title)$/i, kt = (e) => (t, ...i) => ({ _$litType$: e, strings: t, values: i }), n = kt(1), Q = kt(2), A = /* @__PURE__ */ Symbol.for("lit-noChange"), l = /* @__PURE__ */ Symbol.for("lit-nothing"), mt = /* @__PURE__ */ new WeakMap(), x = z.createTreeWalker(z, 129);
function xt(e, t) {
  if (!X(e) || !e.hasOwnProperty("raw")) throw Error("invalid template strings array");
  return lt !== void 0 ? lt.createHTML(t) : t;
}
const Wt = (e, t) => {
  const i = e.length - 1, s = [];
  let a, r = t === 2 ? "<svg>" : t === 3 ? "<math>" : "", o = P;
  for (let c = 0; c < i; c++) {
    const d = e[c];
    let u, p, h = -1, g = 0;
    for (; g < d.length && (o.lastIndex = g, p = o.exec(d), p !== null); ) g = o.lastIndex, o === P ? p[1] === "!--" ? o = dt : p[1] !== void 0 ? o = ut : p[2] !== void 0 ? (wt.test(p[2]) && (a = RegExp("</" + p[2], "g")), o = k) : p[3] !== void 0 && (o = k) : o === k ? p[0] === ">" ? (o = a ?? P, h = -1) : p[1] === void 0 ? h = -2 : (h = o.lastIndex - p[2].length, u = p[1], o = p[3] === void 0 ? k : p[3] === '"' ? pt : ht) : o === pt || o === ht ? o = k : o === dt || o === ut ? o = P : (o = k, a = void 0);
    const y = o === k && e[c + 1].startsWith("/>") ? " " : "";
    r += o === P ? d + Ut : h >= 0 ? (s.push(u), d.slice(0, h) + _t + d.slice(h) + v + y) : d + v + (h === -2 ? c : y);
  }
  return [xt(e, r + (e[i] || "<?>") + (t === 2 ? "</svg>" : t === 3 ? "</math>" : "")), s];
};
class C {
  constructor({ strings: t, _$litType$: i }, s) {
    let a;
    this.parts = [];
    let r = 0, o = 0;
    const c = t.length - 1, d = this.parts, [u, p] = Wt(t, i);
    if (this.el = C.createElement(u, s), x.currentNode = this.el.content, i === 2 || i === 3) {
      const h = this.el.content.firstChild;
      h.replaceWith(...h.childNodes);
    }
    for (; (a = x.nextNode()) !== null && d.length < c; ) {
      if (a.nodeType === 1) {
        if (a.hasAttributes()) for (const h of a.getAttributeNames()) if (h.endsWith(_t)) {
          const g = p[o++], y = a.getAttribute(h).split(v), f = /([.?@])?(.*)/.exec(g);
          d.push({ type: 1, index: r, name: f[2], strings: y, ctor: f[1] === "." ? Ft : f[1] === "?" ? Bt : f[1] === "@" ? Zt : F }), a.removeAttribute(h);
        } else h.startsWith(v) && (d.push({ type: 6, index: r }), a.removeAttribute(h));
        if (wt.test(a.tagName)) {
          const h = a.textContent.split(v), g = h.length - 1;
          if (g > 0) {
            a.textContent = U ? U.emptyScript : "";
            for (let y = 0; y < g; y++) a.append(h[y], O()), x.nextNode(), d.push({ type: 2, index: ++r });
            a.append(h[g], O());
          }
        }
      } else if (a.nodeType === 8) if (a.data === vt) d.push({ type: 2, index: r });
      else {
        let h = -1;
        for (; (h = a.data.indexOf(v, h + 1)) !== -1; ) d.push({ type: 7, index: r }), h += v.length - 1;
      }
      r++;
    }
  }
  static createElement(t, i) {
    const s = z.createElement("template");
    return s.innerHTML = t, s;
  }
}
function j(e, t, i = e, s) {
  if (t === A) return t;
  let a = s !== void 0 ? i._$Co?.[s] : i._$Cl;
  const r = R(t) ? void 0 : t._$litDirective$;
  return a?.constructor !== r && (a?._$AO?.(!1), r === void 0 ? a = void 0 : (a = new r(e), a._$AT(e, i, s)), s !== void 0 ? (i._$Co ??= [])[s] = a : i._$Cl = a), a !== void 0 && (t = j(e, a._$AS(e, t.values), a, s)), t;
}
class It {
  constructor(t, i) {
    this._$AV = [], this._$AN = void 0, this._$AD = t, this._$AM = i;
  }
  get parentNode() {
    return this._$AM.parentNode;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  u(t) {
    const { el: { content: i }, parts: s } = this._$AD, a = (t?.creationScope ?? z).importNode(i, !0);
    x.currentNode = a;
    let r = x.nextNode(), o = 0, c = 0, d = s[0];
    for (; d !== void 0; ) {
      if (o === d.index) {
        let u;
        d.type === 2 ? u = new E(r, r.nextSibling, this, t) : d.type === 1 ? u = new d.ctor(r, d.name, d.strings, this, t) : d.type === 6 && (u = new Kt(r, this, t)), this._$AV.push(u), d = s[++c];
      }
      o !== d?.index && (r = x.nextNode(), o++);
    }
    return x.currentNode = z, a;
  }
  p(t) {
    let i = 0;
    for (const s of this._$AV) s !== void 0 && (s.strings !== void 0 ? (s._$AI(t, s, i), i += s.strings.length - 2) : s._$AI(t[i])), i++;
  }
}
class E {
  get _$AU() {
    return this._$AM?._$AU ?? this._$Cv;
  }
  constructor(t, i, s, a) {
    this.type = 2, this._$AH = l, this._$AN = void 0, this._$AA = t, this._$AB = i, this._$AM = s, this.options = a, this._$Cv = a?.isConnected ?? !0;
  }
  get parentNode() {
    let t = this._$AA.parentNode;
    const i = this._$AM;
    return i !== void 0 && t?.nodeType === 11 && (t = i.parentNode), t;
  }
  get startNode() {
    return this._$AA;
  }
  get endNode() {
    return this._$AB;
  }
  _$AI(t, i = this) {
    t = j(this, t, i), R(t) ? t === l || t == null || t === "" ? (this._$AH !== l && this._$AR(), this._$AH = l) : t !== this._$AH && t !== A && this._(t) : t._$litType$ !== void 0 ? this.$(t) : t.nodeType !== void 0 ? this.T(t) : Ht(t) ? this.k(t) : this._(t);
  }
  O(t) {
    return this._$AA.parentNode.insertBefore(t, this._$AB);
  }
  T(t) {
    this._$AH !== t && (this._$AR(), this._$AH = this.O(t));
  }
  _(t) {
    this._$AH !== l && R(this._$AH) ? this._$AA.nextSibling.data = t : this.T(z.createTextNode(t)), this._$AH = t;
  }
  $(t) {
    const { values: i, _$litType$: s } = t, a = typeof s == "number" ? this._$AC(t) : (s.el === void 0 && (s.el = C.createElement(xt(s.h, s.h[0]), this.options)), s);
    if (this._$AH?._$AD === a) this._$AH.p(i);
    else {
      const r = new It(a, this), o = r.u(this.options);
      r.p(i), this.T(o), this._$AH = r;
    }
  }
  _$AC(t) {
    let i = mt.get(t.strings);
    return i === void 0 && mt.set(t.strings, i = new C(t)), i;
  }
  k(t) {
    X(this._$AH) || (this._$AH = [], this._$AR());
    const i = this._$AH;
    let s, a = 0;
    for (const r of t) a === i.length ? i.push(s = new E(this.O(O()), this.O(O()), this, this.options)) : s = i[a], s._$AI(r), a++;
    a < i.length && (this._$AR(s && s._$AB.nextSibling, a), i.length = a);
  }
  _$AR(t = this._$AA.nextSibling, i) {
    for (this._$AP?.(!1, !0, i); t !== this._$AB; ) {
      const s = ct(t).nextSibling;
      ct(t).remove(), t = s;
    }
  }
  setConnected(t) {
    this._$AM === void 0 && (this._$Cv = t, this._$AP?.(t));
  }
}
class F {
  get tagName() {
    return this.element.tagName;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  constructor(t, i, s, a, r) {
    this.type = 1, this._$AH = l, this._$AN = void 0, this.element = t, this.name = i, this._$AM = a, this.options = r, s.length > 2 || s[0] !== "" || s[1] !== "" ? (this._$AH = Array(s.length - 1).fill(new String()), this.strings = s) : this._$AH = l;
  }
  _$AI(t, i = this, s, a) {
    const r = this.strings;
    let o = !1;
    if (r === void 0) t = j(this, t, i, 0), o = !R(t) || t !== this._$AH && t !== A, o && (this._$AH = t);
    else {
      const c = t;
      let d, u;
      for (t = r[0], d = 0; d < r.length - 1; d++) u = j(this, c[s + d], i, d), u === A && (u = this._$AH[d]), o ||= !R(u) || u !== this._$AH[d], u === l ? t = l : t !== l && (t += (u ?? "") + r[d + 1]), this._$AH[d] = u;
    }
    o && !a && this.j(t);
  }
  j(t) {
    t === l ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, t ?? "");
  }
}
class Ft extends F {
  constructor() {
    super(...arguments), this.type = 3;
  }
  j(t) {
    this.element[this.name] = t === l ? void 0 : t;
  }
}
class Bt extends F {
  constructor() {
    super(...arguments), this.type = 4;
  }
  j(t) {
    this.element.toggleAttribute(this.name, !!t && t !== l);
  }
}
class Zt extends F {
  constructor(t, i, s, a, r) {
    super(t, i, s, a, r), this.type = 5;
  }
  _$AI(t, i = this) {
    if ((t = j(this, t, i, 0) ?? l) === A) return;
    const s = this._$AH, a = t === l && s !== l || t.capture !== s.capture || t.once !== s.once || t.passive !== s.passive, r = t !== l && (s === l || a);
    a && this.element.removeEventListener(this.name, this, s), r && this.element.addEventListener(this.name, this, t), this._$AH = t;
  }
  handleEvent(t) {
    typeof this._$AH == "function" ? this._$AH.call(this.options?.host ?? this.element, t) : this._$AH.handleEvent(t);
  }
}
class Kt {
  constructor(t, i, s) {
    this.element = t, this.type = 6, this._$AN = void 0, this._$AM = i, this.options = s;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  _$AI(t) {
    j(this, t);
  }
}
const Qt = G.litHtmlPolyfillSupport;
Qt?.(C, E), (G.litHtmlVersions ??= []).push("3.3.3");
const Vt = (e, t, i) => {
  const s = i?.renderBefore ?? t;
  let a = s._$litPart$;
  if (a === void 0) {
    const r = i?.renderBefore ?? null;
    s._$litPart$ = a = new E(t.insertBefore(O(), r), r, void 0, i ?? {});
  }
  return a._$AI(e), a;
};
const Y = globalThis;
class D extends S {
  constructor() {
    super(...arguments), this.renderOptions = { host: this }, this._$Do = void 0;
  }
  createRenderRoot() {
    const t = super.createRenderRoot();
    return this.renderOptions.renderBefore ??= t.firstChild, t;
  }
  update(t) {
    const i = this.render();
    this.hasUpdated || (this.renderOptions.isConnected = this.isConnected), super.update(t), this._$Do = Vt(i, this.renderRoot, this.renderOptions);
  }
  connectedCallback() {
    super.connectedCallback(), this._$Do?.setConnected(!0);
  }
  disconnectedCallback() {
    super.disconnectedCallback(), this._$Do?.setConnected(!1);
  }
  render() {
    return A;
  }
}
D._$litElement$ = !0, D.finalized = !0, Y.litElementHydrateSupport?.({ LitElement: D });
const Jt = Y.litElementPolyfillSupport;
Jt?.({ LitElement: D });
(Y.litElementVersions ??= []).push("4.2.2");
const m = (e) => Array.isArray(e) ? e : [], M = (e) => typeof e == "object" && e && "numerator" in e ? Number(e.numerator) / Number(e.denominator) : Number(e);
function T(e) {
  const [t, i = ""] = e.replace(",", ".").split(".");
  if (!/^-?\d+(?:[.,]\d{1,2})?$/.test(e)) throw Error("Invalid currency amount");
  return Number(t + i.padEnd(2, "0"));
}
function gt(e) {
  return new Intl.DateTimeFormat("sv-SE", { timeZone: e }).format(/* @__PURE__ */ new Date());
}
function Gt(e, t) {
  const i = String(e ?? "");
  return /^\d{4}-\d\d-\d\d/.test(i) ? /[Zz]$|[+-]\d\d:?\d\d$/.test(i) && Number.isFinite(Date.parse(i)) ? new Intl.DateTimeFormat("pl-PL", {
    timeZone: t,
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit"
  }).format(new Date(i)) : i.slice(0, 10).split("-").reverse().join(".") + (i.length > 10 ? " " + i.slice(11, 16) : "") : i || "—";
}
function $(e) {
  return {
    lidl_plus: "Lidl Plus",
    biedronka: "Biedronka",
    rossmann: "Rossmann",
    dm: "dm",
    kaufland: "Kaufland",
    manual: "Zakupy ręczne"
  }[String(e)] ?? String(e ?? "—");
}
const Xt = {
  overview: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  receipts: "M5 3h14v18l-3-2-4 2-4-2-3 2z M9 8h6 M9 12h6",
  products: "M3 7l9-5 9 5v10l-9 5-9-5z M3 7l9 5 9-5 M12 12v10 M8 5l9 5",
  analytics: "M4 20V10m8 10V4m8 16v-7",
  coupons: "M3 3h10l9 9-10 10-9-9z M8 8h.1",
  shopping: "M2 4h3l3 12h11l3-9H6 M9 20h.1 M18 20h.1",
  settings: "M3 6h4m4 0h10M3 12h11m4 0h3M3 18h4m4 0h10M7 4h4v4H7zM14 10h4v4h-4zM7 16h4v4H7z",
  reload: "M20 5v6h-6 M20 11a8 8 0 1 0-1 6",
  search: "M17 17l5 5 M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0",
  wallet: "M20 7H4V5l13-3v5 M4 7v13h16V7 M20 12h-6v4h6"
}, H = (e) => n`<svg
    width="19"
    height="19"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.85"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
  >
    <path d=${Xt[e]} />
  </svg>`, zt = [
  "accounts",
  "categories",
  "mapping",
  "settings",
  "budgets",
  "notifications",
  "lists",
  "intelligence",
  "database",
  "diagnostics"
], Yt = ["overview", "receipts", "products", "analytics", "coupons", "shopping", "settings"], te = {
  categories: "catalog",
  mapping: "mappings",
  settings: "rules",
  product_detail: "product"
};
function tt(e) {
  return zt.includes(e) ? "settings" : ["product_detail", "prices"].includes(e) ? "products" : e === "loyalty" ? "coupons" : ["predictions", "suggestions", "shopping_items"].includes(e) ? "shopping" : e;
}
function St(e, t, i = !1) {
  const s = i ? { settings: "accounts", shopping: "suggestions" }[t] ?? t : t;
  return n`<button
    aria-current=${(i ? tt(e.view) : e.view) === t ? "page" : "false"}
    @click=${() => e.navigate(s)}
  >
    ${i ? H(t) : l}${e.t(i ? t : te[t] ?? t)}
  </button>`;
}
function ee(e) {
  const t = {
    products: ["products", "prices"],
    settings: zt,
    coupons: ["coupons", "loyalty"],
    shopping: ["suggestions", "shopping_items", "predictions"]
  }[tt(e.view)];
  return t ? n`<div class="sub">${t.map((i) => St(e, i))}</div>` : l;
}
function ie(e) {
  const t = (e.directory.accounts ?? []).filter((i) => i.retailer !== "manual");
  return n`<div class="cards">
      ${t.map((i) => {
    const s = i.sync ?? {}, a = s.last_error, r = e.syncing === i.id || i.busy, o = Date.parse(String(s.retry_deadline)) > Date.now();
    return n`<section>
          <div class="line">
            <h3>${i.name}</h3>
            <b>${e.t(r ? "syncing" : i.enabled ? String(s.status ?? "pending") : "paused")}</b>
          </div>
          ${Object.entries(i.jobs ?? {}).map(([c, d]) => {
      const u = d;
      return n`<p>${e.t("job_" + c)} · ${e.t(String(u.status ?? "pending"))} ${u.count ?? ""} ${u.expected != null ? "/ " + u.expected : ""} ${u.auth ? e.t(String(u.auth)) : ""}</p>`;
    })}
          ${i.retailer === "dm" ? n`<small>${e.t("dm_login")}</small>` : l}
          ${["lidl_plus", "biedronka"].includes(String(i.retailer)) ? n`<small>${e.t("portal_login")}</small>` : l}
          ${Object.entries(s.features ?? {}).map(([c, d]) => {
      const u = d;
      return n`<div class="row">
              <span>${e.t(c === "history" ? "job_history" : c)}<small>${e.t("last_success")} · ${e.date(u.last_success)}</small></span
              >${e.t(String(u.status))}
            </div>`;
    })}
          ${a ? n`<p>
                ${e.t("sync_issue")} · ${e.t(String(a.category))} · ${e.t(String(a.stage))} · ${a.code}
                · ${a.exception} · ${a.duration_ms} ms
              </p>` : l}
          ${o ? n`<p>
                ${e.t(String(s.retry_reason))} · ${e.t("retry_at")} ${e.date(s.retry_deadline)}
              </p>` : l}
          <button
            class="primary"
            ?disabled=${!!e.syncing || !!r || !i.enabled || o}
            @click=${() => e.syncAccount(String(i.id))}
          >
            ${e.t("synchronize")}
          </button>
          <button ?disabled=${!!r || !i.enabled || o} @click=${() => e.edit("history", { account: i.id })}>${e.t("job_history")}</button>
          ${i.retailer === "lidl_plus" ? n`<button ?disabled=${!!r || !i.enabled} @click=${() => e.edit("repair", { account: i.id })}>${e.t("job_repair")}</button>` : l}
          ${r ? n`<button @click=${() => e.edit("pause_history", { account: i.id })}>${e.t("pause_history")}</button>` : l}
          ${i.retailer === "biedronka" ? n`<button @click=${async () => {
      const c = await e.edit("inbox", { account: i.id }, !1);
      e.inbox = { ...e.inbox, [String(i.id)]: m(c) };
    }}>${e.t("inbox")}</button>
          ${(e.inbox[String(i.id)] ?? []).map((c) => n`<p><b>${c.title}</b> ${c.message}</p>`)}` : l}
        </section>`;
  })}
    </div>
    <a style="color:var(--link)" href="/config/integrations/integration/basketiq"
      >${e.t("settings_ha")} →</a
    >`;
}
function se(e, t) {
  const i = e.directory.accounts?.find((s) => s.id === e.account);
  return t.length ? [...new Set(t.map((s) => String(s.status)))].map(
    (s) => n`<h3>${$(i?.retailer)} · ${e.t(s)}</h3>
            <div class="cards">
              ${t.filter((a) => a.status === s).map((a) => {
      const r = a.free === !0 && (!a.end || Date.parse(String(a.end)) > Date.now()) && (!a.start || Date.parse(String(a.start)) <= Date.now()) && s === "available" && i?.enabled && i.activation && a.external !== "*";
      return n`<section>
                    <small>${e.t(String(a.kind))} · ${i?.name}</small>
                    <h3>${a.title || "—"}</h3>
                    <p>${e.t("end")} · ${e.date(a.end)}</p>
                    ${r ? n`<small>${e.t("eligible")}</small
                          ><button
                            class="primary"
                            ?disabled=${e.busy}
                            @click=${() => e.action("activate", { account: e.account, external: a.external })}
                          >
                            ${e.t("activate")}
                          </button>` : n`<small>${e.t(s === "available" ? "unavailable" : s)}</small>`}
                    <button
                      class="link"
                      @click=${() => {
        e.editor = a, e.updateComplete.then(
          () => e.renderRoot.querySelector("#coupon")?.showModal()
        );
      }}
                    >
                      ${e.t("coupon_link")}
                    </button>
                  </section>`;
    })}
            </div>`
  ) : n`<p>${e.t("empty")}</p>`;
}
function ae(e, t) {
  const i = (a) => e.value(a, "amount", String(t.currency ?? ""));
  return n`<div class="table responsive">
    <table>
      <thead>
        <tr>
          ${["name", "quantity", "recorded", "per_unit", "allocated", "paid", "refund"].map((a) => n`<th>${e.t(a)}</th>`)}
          <th></th>
        </tr>
      </thead>
      <tbody>
        ${m(t.items).map(
    (a) => n`<tr>
              <td>
                <button class="link" @click=${() => e.openProduct({ ...a, retailer: t.retailer })}>
                  ${a.canonical_name ?? a.name}</button
                >${a.canonical_name ? n`<small>${a.name}</small>` : l}
              </td>
              <td data-label=${e.t("quantity")}>
                ${e.value(a.quantity, "quantity")}
                ${a.unit === "piece" ? e.t("pcs") : e.t(String(a.unit ?? ""))}
              </td>
              <td data-label=${e.t("price")}>${i(a.price)}</td>
              <td data-label=${e.t("per_unit")}>${i(a.effective_price)}</td>
              <td data-label=${e.t("allocated")}>${i(a.allocated)}</td>
              <td data-label=${e.t("paid")}>
                <b>${i("paid" in a ? a.paid : a.net ?? a.total)}</b>
              </td>
              <td>${a.refund ? e.t("refund") : ""}</td>
              <td>
                <button class="link" @click=${() => e.assign(a)}>${e.t("mapping")}</button
                ><button
                  class="link"
                  @click=${() => {
      e.editor = a, e.effective = null;
    }}
                >
                  ${e.t("effective_rule")}
                </button>
              </td>
            </tr>`
  )}
      </tbody>
    </table>
  </div>`;
}
function At(e, t) {
  return n`<div class="sub">
      ${["recent_products", "frequent", "impact", "increase", "decrease"].map((i, s) => {
    const a = ["newest", "frequent", "highest", "increase", "decrease"][s];
    return n`<button
          aria-current=${e.sort === a ? "page" : "false"}
          @click=${() => e.navigate(s > 2 ? "prices" : "products", e.filters, a)}
        >
          ${e.t(i)}
        </button>`;
  })}
    </div>
    ${t.length ? n`<section>
          ${t.map(
    (i) => n`<div class="row item-row">
                ${String(i.image ?? "").startsWith("data:image/") ? n`<img width="42" height="42" alt="" src=${i.image} />` : l}<span
                  ><button class="link" @click=${() => e.openProduct(i)}>
                    ${i.canonical_name || i.name}
                  </button>
                  <small
                    >${$(i.retailer)} · ${e.date(i.last_purchase ?? i.last_observed)}
                    ${i.canonical_name ? " · " + i.name : ""}</small
                  ></span
                >
                <span>${i.visits ?? i.occurrences ?? i.observations} ×</span>
                <strong
                  >${"amount" in i ? e.value(i.amount, "amount", String(i.currency ?? "")) : e.value(i.change_percent) + "%"}</strong
                >
                <button @click=${() => e.assign(i)}>${e.t("mapping")}</button>
              </div>`
  )}
        </section>` : n`<p>${e.t("empty")}</p>`}`;
}
function ne(e, t) {
  return t.length ? n`<section class="shop">
    ${t.map((i) => {
    const s = ["pending", "accepted", "snoozed"].includes(String(i.status)), a = String(i.id), r = m(i.coupons);
    return n`<div class="row">
        ${s ? n`<input
              type="checkbox"
              aria-label=${e.t("selected") + " " + i.name}
              .checked=${e.checked.has(a)}
              @change=${(o) => {
      const c = new Set(e.checked);
      o.target.checked ? c.add(a) : c.delete(a), e.checked = c;
    }}
            />` : l}
        <span
          ><b>${i.name}</b> · ${e.value(i.quantity, "quantity")} ${e.value(i.unit, "unit")}
          <small>${e.t("predicted")} · ${e.date(i.predicted)}</small>
          ${r.length ? n`<small>${e.t("coupons")} · ${r.map((o) => o.title).join(", ")}</small>` : l}</span
        >
        <span
          >${e.t(String(i.status))}<small
            >${i.destination ? e.value(i.destination, "current_list") : l}
            ${i.write_status ? e.value(i.write_status, "write_status") : l}
            ${i.confidence ? n`${e.t("confidence")} · ${e.value(i.confidence, "confidence")}` : l}</small
          ></span
        >
        ${i.equivalent ? n`<button class="link" @click=${() => e.navigate("prices", { equivalent: i.equivalent })}>
              ${e.t("prices")}
            </button>` : l}
        <button
          @click=${() => {
      e.editor = i, e.updateComplete.then(
        () => e.renderRoot.querySelector("#suggestion")?.showModal()
      );
    }}
        >
          ${e.t(s ? "edit" : "details")}
        </button>
      </div>`;
  })}
  </section>` : n`<section>${e.t("no_suggestions")}</section>`;
}
function re(e, t) {
  return n`<div class="actions">
      <button @click=${() => e.navigate("lists")}>${e.t("advanced")}</button
      ><button class="primary" @click=${() => {
    e.edit("generate", {});
  }}>${e.t("generate")}</button>
    </div>
    ${ne(e, t)}
    ${e.checked.size ? n`<form
          @submit=${(i) => {
    const { status: s } = e.formData(i);
    e.edit("suggestions", { keys: [...e.checked], status: s });
  }}
        >
          ${e.select("status", e.choices(["accepted", "rejected", "added"]), "accepted", !1)}
          <button class="primary">${e.t("bulk_shopping")} (${e.checked.size})</button>
        </form>` : l}
    ${e.editor ? n`<dialog id="suggestion" @close=${() => e.editor = null}>
          <div class="line">
            <h3>${e.editor.name}</h3>
            <button @click=${() => e.editor = null}>${e.t("close")}</button>
          </div>
          <p>
            ${e.value(e.editor.status, "status")} · ${e.value(e.editor.quantity, "quantity")}
            ${e.value(e.editor.unit, "unit")}
          </p>
          ${e.editor?.equivalent ? n`<button @click=${() => e.navigate("prices", { equivalent: e.editor?.equivalent })}>
                ${e.t("show_prices")}
              </button>` : l}
          ${e.editor?.coupons ? n`<h3>${e.t("applicable_coupons")}</h3>
                ${e.table(e.editor.coupons, ["title", "retailer", "status", "start", "end"])}` : l}
          ${e.editor && ["pending", "accepted", "snoozed"].includes(String(e.editor.status)) ? n` <form
                @submit=${(i) => {
    const s = e.formData(i);
    e.edit("suggestions", {
      keys: [e.editor?.id],
      name: s.name,
      quantity: s.quantity.replace(",", "."),
      status: s.status,
      ...s.todo_destination ? { destination: s.todo_destination } : {},
      ...s.snooze ? { snooze: s.snooze } : {}
    });
  }}
              >
                <label
                  >${e.t("name")}<input name="name" required maxlength="191" .value=${String(e.editor.name)}
                /></label>
                <label
                  >${e.t("quantity")}<input name="quantity" required .value=${String(e.editor.quantity)}
                /></label>
                ${e.select("status", e.choices(["added", "accepted", "rejected", "snoozed"]), "added", !1)}
                ${e.select("todo_destination", e.todoChoices(), "", !0, "default")}
                <label>${e.t("snoozed")}<input name="snooze" type="date" /></label>
                <button class="primary">${e.t("save")}</button>
              </form>` : l}
        ${e.error ? n`<p class="error" role="alert">${e.t("failed")}</p>` : l}</dialog>` : l}`;
}
function oe(e, t) {
  const i = (e.directory.accounts ?? []).filter(
    (s) => s.retailer === "biedronka" && s.enabled !== !1
  );
  return n` ${i.length ? n`<details ?open=${!!e.priceBarcode}>
          <summary>${e.t("current_price")}</summary>
          <form
            @submit=${async (s) => {
    const a = await e.edit("product_search", e.formData(s), !1);
    e.priceProducts = a ?? [];
  }}
          >
            ${e.select("account", i, "", !1)}
            <label>${e.t("search")}<input name="query" maxlength="191" required /></label>
            <button>${e.t("product_search")}</button>
          </form>
          ${e.table(e.priceProducts, ["name", "ean", "retailer_code"], {
    action: "current_price",
    run: (s) => {
      s.ean && (e.priceBarcode = String(s.ean));
    }
  })}
          <form
            @submit=${async (s) => {
    e.priceResult = await e.edit("current_price", e.formData(s), !1) ?? null;
  }}
          >
            ${e.select("account", i, "", !1)}
            <label>${e.t("store_name")}<input name="store" required maxlength="24" /></label>
            <label
              >${e.t("ean")}<input
                name="ean"
                .value=${e.priceBarcode}
                required
                inputmode="numeric"
                pattern="[0-9]{8,14}"
            /></label>
            <button>${e.t("current_price")}</button>
          </form>
          ${e.priceResult ? e.table(
    [e.priceResult],
    ["store", "observed", "currency", "current", "regular", "promotional", "available"],
    { money: !0, run: () => {
    } }
  ) : l}
        </details>` : l}
    ${["increase", "decrease"].includes(e.sort) ? At(e, t) : l}
    <h3>${e.t("historical_prices")}</h3>
    ${e.table(
    t,
    [
      "name",
      "retailer",
      "currency",
      "unit",
      "last_observed",
      "last",
      "min",
      "max",
      "median",
      "average",
      "change_percent",
      "observations"
    ],
    {
      money: !0,
      action: "history_price",
      run: (s) => {
        e.editor = s;
      }
    }
  )}
    ${e.editor?.history ? e.table(
    e.editor.history.map((s) => ({ ...s, currency: e.editor?.currency })),
    ["date", "price"],
    { money: !0, run: () => {
    } }
  ) : l}
    <h3>${e.t("shrinkflation")}</h3>
    ${e.shrinkage.length ? e.table(
    e.shrinkage,
    [
      "name",
      "status",
      "currency",
      "unit",
      "before",
      "after",
      "old_size",
      "new_size",
      "old_price",
      "new_price"
    ],
    {
      money: !0,
      action: "confirm_package",
      run: (s) => {
        e.editor = s;
      }
    }
  ) : n`<p>${e.t("insufficient_evidence")}</p>`}
    ${e.editor?.old_size ? n`<form
          @submit=${(s) => {
    const { confirmed: a } = e.formData(s);
    e.edit("confirm_shrinkflation", {
      key: e.editor?.id,
      confirmed: a === "on",
      filters: e.filters
    });
  }}
        >
          <label
            ><input type="checkbox" name="confirmed" .checked=${e.editor.status === "confirmed_reduction"} />
            ${e.t("confirm_replacement")}</label
          ><button>${e.t("save")}</button>
        </form>` : l}
    <h3>${e.t("price_index")}</h3>
    <p>${e.t("index_note")}</p>
    ${e.table(e.indexResult, [
    "currency",
    "reference_start",
    "reference_end",
    "index",
    "coverage_percent",
    "reference_products",
    "comparable"
  ])}`;
}
const W = ["#159b79", "#4273ae", "#df983d", "#896bb6", "#86cfb2", "#bb6170"];
function ft(e, t, i, s, a = "daily") {
  const r = t.slice().reverse().filter((h) => h[s] != null);
  if (!r.length) return e.t("empty");
  const o = r.map((h) => Number(h[s])), c = Math.max(0, ...o) || 1, d = Math.min(0, ...o), u = (h) => 100 * (h - d) / (c - d), p = (h) => e.value(h, s, i);
  return n`<section>
    <div class="line">
      <h3>${e.t(s === "receipts" ? "frequency" : "trend")}</h3>
      <small>${s === "receipts" ? e.t("receipts") : i} · ${e.t(a)}</small>
    </div>
    <div class="plot">
      <div class="axis">
        ${[4, 3, 2, 1, 0].map(
    (h) => n`<span
              >${new Intl.NumberFormat("pl-PL", { maximumFractionDigits: 2 }).format(
      (d + (c - d) * h / 4) / (s === "receipts" ? 1 : 100)
    )}</span
            >`
  )}
      </div>
      <div class="bars">
        ${r.map((h, g) => {
    const y = e.date(h.period) + " · " + p(h[s]);
    return n`<button
            aria-label=${y}
            title=${y}
            @focus=${() => e.hint = y}
            @blur=${() => e.hint = ""}
            @mouseenter=${() => e.hint = y}
            @mouseleave=${() => e.hint = ""}
            @click=${() => {
      const f = new Date(String(h.period)), _ = new Date(f);
      a === "weekly" && _.setUTCDate(_.getUTCDate() + 6), e.navigate("receipts", {
        ...e.filters,
        start: String(h.period) < String(e.filters.start) ? e.filters.start : h.period,
        end: _.toISOString().slice(0, 10) > String(e.filters.end) ? e.filters.end : _.toISOString().slice(0, 10),
        ...i ? { currency: i } : {}
      });
    }}
          >
            <i
              style="height:${Math.abs(u(o[g]) - u(0))}%;position:absolute;bottom:${Math.min(
      u(0),
      u(o[g])
    )}%;margin:0;left:0;right:0;margin-inline:auto;background:${o[g] < 0 ? "#bb6170" : ""}"
            ></i>
            ${g % Math.ceil(r.length / 5) === 0 ? n`<small>${e.date(h.period).slice(0, 5)}</small>` : l}
          </button>`;
  })}
      </div>
    </div>
    <small style="min-height:18px;padding-top:8px"
      >${e.hint || [e.date(r[0].period), e.date(r.at(-1)?.period)].join(" – ")}</small
    >
  </section>`;
}
function yt(e, t, i, s) {
  const a = t.filter((d) => d.amount != null).slice(0, 6), r = a.reduce((d, u) => d + Math.max(0, Number(u.amount)), 0);
  let o = 0;
  const c = (d) => s === "retailer" ? $(d.target) : e.lookup(s, d.target);
  return n`<section>
    <div class="line">
      <h3>${e.t(s === "retailer" ? "stores" : "by_category")}${t.length > 6 ? " · Top 6" : ""}</h3>
      <small>${i}</small>
    </div>
    <div class="breakdown">
      ${r && a.every((d) => Number(d.amount) >= 0) ? n`<svg viewBox="0 0 120 120" aria-hidden="true">
            ${a.map((d, u) => {
    const p = Number(d.amount) / r * 100, h = o;
    return o += p, Q`<circle cx="60" cy="60" r="48" transform="rotate(-90 60 60)" fill="none" stroke=${W[u]} stroke-width="16" pathLength="100" stroke-dasharray="${p} ${100 - p}" stroke-dashoffset=${-h} />`;
  })}
          </svg>` : l}
      <div class="legend">
        ${a.length ? a.map(
    (d, u) => n`<button
                  class="row"
                  @click=${() => d.target ? e.navigate("receipts", {
      ...e.filters,
      [s]: d.target,
      ...i ? { currency: i } : {}
    }) : e.navigate("mapping", e.filters)}
                >
                  <span><i class="dot" style="background:${W[u]}"></i>${c(d)}</span
                  ><strong>${e.value(d.amount, "amount", i)}</strong>
                </button>`
  ) : e.t("empty")}
      </div>
    </div>
  </section>`;
}
function et(e, t, i = !1) {
  const s = ["date", "store_name", "account", "entries", "known_savings", "total", "receipt"];
  return t.length ? n`<div class="table responsive">
        <table>
          <thead>
            <tr>
              ${s.map((a) => n`<th>${e.t(a)}</th>`)}
            </tr>
          </thead>
          <tbody>
            ${t.map(
    (a) => n`<tr style="cursor:pointer" @click=${() => e.openReceipt(a)}>
                  ${[
      e.date(a.purchased),
      n`<b>${$(a.retailer)}</b><small>${a.store_name}</small>`,
      a.account_name,
      a.item_count ?? "—",
      e.value(a.savings, "savings", String(a.currency ?? "")),
      n`<b>${e.value(a.total, "total", String(a.currency ?? ""))}</b>${a.complete ? l : n`<small class="error">${e.t("incomplete")}</small>`}`,
      n`<button class="link">${e.t("receipt")}</button>`
    ].map(
      (r, o) => n`<td
                        data-label=${i && o !== 3 && o !== 4 && o !== 5 || o === 6 ? "" : e.t(s[o])}
                      >
                        ${r}
                      </td>`
    )}
                </tr>`
  )}
          </tbody>
        </table>
      </div>` : n`<p>${e.t("no_data")}</p>`;
}
function ce(e, t) {
  const i = m(t.currency_totals), s = e.view === "analytics", a = e.extra.upcoming ?? {}, r = (o, c) => n`<div class="line">
      <h3>${e.t(o)}</h3>
      <button
        class="link"
        @click=${() => e.navigate(
    c,
    ["receipts", "products", "prices"].includes(c) ? e.filters : {},
    o === "frequent" ? "frequent" : o === "impact" ? "highest" : "newest"
  )}
      >
        ${e.t("all")} →
      </button>
    </div>`;
  return n`${e.stale() ? n`<button class="link" @click=${() => e.navigate("accounts")}>${e.t("stale")} →</button>` : l}
    ${i.length ? l : n`<section>${e.t("no_data")}</section>`}
    ${i.map((o) => {
    const c = String(o.currency ?? ""), d = (h) => m(t[h]).filter((g) => g.currency === o.currency), u = d("daily").length > 45 ? "weekly" : "daily", p = d("comparison")[0]?.change_percent;
    return n`${o.incomplete || o.known_totals !== void 0 && o.known_totals !== o.receipts ? n`<p class="error">${e.t("incomplete")} · ${c}</p>` : l}
        <div class="kpis">
          ${["actual_paid", "known_savings", "receipts", "average_basket"].map(
      (h, g) => n`<button
                class="kpi"
                @click=${() => e.navigate("receipts", { ...e.filters, ...c ? { currency: c } : {} })}
              >
                <span>${e.t(h)}</span
                ><b class="symbol">${H(["wallet", "coupons", "receipts", "shopping"][g])}</b
                ><strong>${e.value(o[h], h, c)}</strong> ${g === 0 && p != null ? n`<small
                      >${M(p) > 0 ? "+" : ""}${M(p).toLocaleString("pl-PL", {
        maximumFractionDigits: 1
      })}%
                      ${e.t("previous_window")}</small
                    >` : l}
              </button>`
    )}
        </div>
        <div class="grid">
          ${ft(e, d(u), c, "actual_paid", u)}${yt(
      e,
      d("category"),
      c,
      "category"
    )}
        </div>
        <div class="grid">
          ${s ? ft(e, d(u), c, "receipts", u) : Z(
      e,
      m(e.extra.budgets).filter((h) => h.currency === o.currency)
    )}${yt(e, d("retailer"), c, "retailer")}
        </div> `;
  })}
    ${!i.length || s ? Z(e, m(e.extra.budgets)) : m(e.extra.budgets).some((o) => !i.some((c) => c.currency === o.currency)) ? Z(
    e,
    m(e.extra.budgets).filter((o) => !i.some((c) => c.currency === o.currency))
  ) : l}
    <small>${e.t("info_lines")}</small>
    ${s ? n`<div class="grid">
            ${["frequent", "impact"].map(
    (o) => n`<section>
                  ${r(o, "products")}${m(e.extra[o]).map(
      (c) => n`<button class="row" @click=${() => e.openProduct(c)}>
                        <span>${c.canonical_name || c.name}<small>${$(c.retailer)}</small></span
                        ><strong
                          >${o === "frequent" ? c.visits ?? c.occurrences : e.value(c.amount, "amount", String(c.currency ?? ""))}</strong
                        >
                      </button>`
    )}
                </section>`
  )}
          </div>
          <section>
            ${r("price_index", "prices")}${e.table(e.indexResult, [
    "currency",
    "index",
    "coverage_percent",
    "comparable"
  ])}
            ${r("shrinkflation", "prices")}${e.shrinkage.length ? e.table(e.shrinkage, ["name", "status", "old_size", "new_size", "unit"]) : e.t("insufficient_evidence")}
          </section>` : n`<section>${r("recent", "receipts")}${et(e, m(e.extra.recent), !0)}</section>
          <div class="grid">
            ${["suggestions", "coupons"].map(
    (o) => n`<section>
                  ${r(o === "coupons" ? "expires" : "upcoming", o)}
                  ${m(a[o]).length ? m(a[o]).map(
      (c) => n`<button
                            class="row"
                            @click=${() => {
        c.account && (e.account = String(c.account)), e.navigate(o);
      }}
                          >
                            <span
                              >${c.title || c.name}<small
                                >${c.retailer ? $(c.retailer) : [c.quantity, c.unit].join(" ")}</small
                              ></span
                            >${e.date(c.end ?? c.predicted)}
                          </button>`
    ) : e.t("empty")}
                </section>`
  )}
          </div>`}`;
}
function Z(e, t) {
  return n`<section>
    <div class="line">
      <h3>${e.t("monthly_budget")}</h3>
      <button class="link" @click=${() => e.navigate("budgets")}>${e.t("budgets")} →</button>
    </div>
    ${t.length ? t.map((i) => {
    const s = (r) => e.value(r, "amount", String(i.currency)), a = M(i.utilized_percent);
    return n`<div class="line">
              <span>${i.name}</span><b>${s(i.actual)} / ${s(i.amount)}</b>
            </div>
            <progress aria-label=${i.name} value=${Math.max(0, a)} max="100"></progress>
            <div class="line">
              <small>${e.t("remaining")} · ${s(i.remaining)}</small
              ><b>${a.toLocaleString("pl-PL", { maximumFractionDigits: 1 })}%</b>
            </div>
            <small
              >${e.t("forecast")} · ${s(i.forecast)} ${i.unknown_lines ? e.t("incomplete") : ""}</small
            >`;
  }) : n`<button @click=${() => e.navigate("budgets")}>${e.t("no_budget")}</button>`}
  </section>`;
}
function le(e, t) {
  const i = /* @__PURE__ */ new Map();
  for (const s of t) {
    const a = s.currency + " / " + String(s.unit);
    i.set(a, [...i.get(a) ?? [], s]);
  }
  return [...i].map(([s, a]) => {
    const r = a.flatMap((f) => m(f.history)), o = r.map((f) => Date.parse(String(f.date))), c = r.map((f) => M(f.price));
    if (!r.length) return l;
    const d = Math.min(...o), u = Math.max(...o), p = Math.min(...c), h = Math.max(...c), g = (f) => d === u ? 300 : 10 + 580 * (Date.parse(String(f.date)) - d) / (u - d), y = (f) => h === p ? 80 : 150 - 140 * (M(f.price) - p) / (h - p);
    return n`<section>
      <div class="line"><h3>${e.t("historical_prices")} · ${s}</h3></div>
      ${a.map(
      (f, _) => n`<span
            ><i class="dot" style="background:${W[_ % 6]}"></i>${$(f.retailer)} · ${f.name}
            ${f.package_size ? [f.package_count, "×", f.package_size, f.package_unit].join(" ") : ""}
          </span>`
    )}
      <small>${e.t("price_window")}</small>
      <div class="line">
        <small>${e.t("min")} · ${e.value(p, "price", String(a[0].currency))}</small
        ><small>${e.t("max")} · ${e.value(h, "price", String(a[0].currency))}</small>
      </div>
      <svg class="pricechart" viewBox="0 0 600 160" preserveAspectRatio="none">
        ${a.map((f, _) => {
      const it = m(f.history), st = W[_ % 6];
      return Q`<polyline stroke=${st} fill="none" stroke-width="2.5" points=${it.map((b) => g(b) + "," + y(b)).join(" ")} />
 ${it.map((b) => {
        const N = $(f.retailer) + " · " + e.date(b.date) + " · " + e.value(b.price, "price", String(f.currency));
        return Q`<circle tabindex="0" role="button" aria-label=${N} cx=${g(b)} cy=${y(b)} r="5" fill=${st} @focus=${() => e.hint = N} @mouseenter=${() => e.hint = N} @click=${() => e.openReceipt(b)} @keydown=${(jt) => {
          jt.key === "Enter" && e.openReceipt(b);
        }}><title>${N}</title></circle>`;
      })}`;
    })}
      </svg>
      <div class="line">
        <small>${e.date(new Date(d).toISOString()).slice(0, 10)}</small><b>${e.hint}</b
        ><small>${e.date(new Date(u).toISOString()).slice(0, 10)}</small>
      </div>
      ${e.table(a, ["retailer", "last", "min", "max", "average", "median", "observations"], {
      money: !0,
      run: () => {
      }
    })}
    </section>`;
  });
}
function de(e) {
  return e.detail ? n`<section>
      <button
        @click=${() => {
    e.detail = null;
  }}
      >
        ${e.t("close")}
      </button>
      <div class="line">
        <h3>${e.date(e.detail.purchased)}</h3>
        <div>
          <small>${e.t("total")}</small>
          <h2>${e.value(e.detail.total, "total", String(e.detail.currency ?? ""))}</h2>
        </div>
      </div>
      <p>
        ${[
    ...new Set(
      [e.detail.account_name, $(e.detail.retailer), e.detail.store_name].filter(Boolean)
    )
  ].join(" · ")}
      </p>
      ${e.detail.receipt_points != null ? n`<p>${e.t("receipt_points")} · ${e.detail.receipt_points}</p>` : l}
      ${e.detail.fiscal_total != null ? n`<p>${e.t("fiscal_total")} · ${e.value(e.detail.fiscal_total, "total", String(e.detail.currency))}</p>` : l}
      ${e.detail.extraction === "pdf_candidate" ? n`<small>${e.t("pdf_candidate")}</small>` : l}
      <div class="cards">${Object.entries(e.detail.coverage ?? {}).map(([t, i]) => n`<small>${e.t(t)} · ${e.t(i ? "yes" : "no")}</small>`)}</div>
      <details>
        <summary>${e.t("receipt_exclusion")}</summary>
        <form
          @submit=${(t) => {
    const { purpose: i, enabled: s } = e.formData(t);
    e.edit("rule", {
      scope: "receipt",
      target: e.detail?.id,
      purpose: i,
      enabled: s === "inherit" ? null : s === "enabled"
    });
  }}
        >
          ${e.select(
    "purpose",
    e.choices([
      "spending",
      "budgets",
      "frequency",
      "inventory",
      "predictions",
      "prices",
      "todo",
      "index",
      "notifications",
      "restricted",
      "ai"
    ]),
    "spending",
    !1
  )}
          ${e.select("enabled", e.choices(["excluded", "enabled", "inherit"]), "excluded", !1)}
          <button>${e.t("save")}</button>
        </form>
      </details>
      ${e.detail.reconciliation ? e.table(
    [{ ...e.detail.reconciliation, currency: e.detail.currency }],
    ["status", "difference", "product_expenditure", "deposits", "returns"],
    { money: !0, run: () => {
    } }
  ) : l}
      ${e.detail.complete ? l : n`<button
            @click=${async () => {
    const t = e.detail;
    await e.edit("retry_receipt", { account: t.account, external: t.external }, !1), e.error || await e.receipt(t);
  }}
          >
            ${e.t("retry")}
          </button>`}
      ${!e.detail.document_html && !e.detail.document_pdf ? n`<p>${e.t("reconstructed")}</p>` : l}
      <p>${e.t("known_savings")} · ${e.value(e.detail.savings, "amount", String(e.detail.currency ?? ""))}</p>
      ${ae(e, e.detail)}
      ${e.editor?.id ? n`<form
            @submit=${async (t) => {
    const i = e.formData(t);
    i.effect === "inspect" ? e.effective = await e.edit("effective_rule", { item: e.editor?.id, purpose: i.purpose }, !1) ?? null : (await e.edit(
      "rule",
      {
        scope: "item",
        target: e.editor?.id,
        purpose: i.purpose,
        enabled: i.effect === "inherit" ? null : i.effect === "enabled"
      },
      !1
    ), e.effective = await e.edit("effective_rule", { item: e.editor?.id, purpose: i.purpose }, !1) ?? null);
  }}
          >
            <strong>${e.editor.name}</strong>
            ${e.select(
    "purpose",
    e.choices([
      "spending",
      "budgets",
      "frequency",
      "inventory",
      "predictions",
      "prices",
      "todo",
      "index",
      "notifications",
      "restricted",
      "ai"
    ]),
    "spending",
    !1
  )}
            ${e.select("effect", e.choices(["inspect", "enabled", "excluded", "inherit"]), "inspect", !1)}
            <button>${e.t("effective_rule")}</button>
          </form>` : l}
      ${e.effective ? e.table(
    [{ ...e.effective, target: e.lookup(String(e.effective.scope), e.effective.target) }],
    ["purpose", "included", "scope", "target"]
  ) : l}
      ${m(e.detail.adjustments).length ? e.table(
    m(e.detail.adjustments).map((t) => ({ ...t, currency: e.detail?.currency })),
    ["kind", "name", "amount"],
    { money: !0, run: () => {
    } }
  ) : l}
      ${e.detail.document_pdf ? n`<details>
            <summary>${e.t("original_pdf")}</summary>
            <form
              @submit=${async (t) => {
    const i = Number(e.formData(t).page_number), s = e.renderRoot.querySelector("#receipt-pdf"), a = String(e.detail?.document_pdf ?? "");
    if (!(!s || !a || e.busy)) {
      e.busy = !0, e.error = !1;
      try {
        const { renderPdf: r } = await import("./pdf-YbHDqCdP.js");
        e.pdfPages = await r(a, i, s), s.hidden = !1;
      } catch {
        e.error = !0;
      } finally {
        e.busy = !1;
      }
    }
  }}
            >
              <label
                >${e.t("page_number")}<input
                  name="page_number"
                  type="number"
                  value="1"
                  min="1"
                  max=${e.pdfPages || 1}
                  required
              /></label>
              <button>${e.t("render_pdf")}</button>
              ${e.pdfPages ? n`<span>${e.pdfPages}</span>` : l}
            </form>
            <canvas id="receipt-pdf" hidden style="max-width:100%;height:auto"></canvas>
            <button
              @click=${() => e.download(
    Uint8Array.from(atob(String(e.detail?.document_pdf)), (t) => t.charCodeAt(0)),
    "basketiq-receipt.pdf"
  )}
            >
              ${e.t("download_pdf")}
            </button>
          </details>` : l}
      ${e.detail.document_html ? n`<details>
            <summary>${e.t("document_layout")}</summary>
            <iframe
              title=${e.t("document_layout")}
              sandbox
              .srcdoc=${String(e.detail.document_html)}
              style="background:white;color-scheme:light;width:100%;height:24rem;border:0"
            ></iframe>
            <button
              @click=${() => {
    e.download(String(e.detail?.document_html), "basketiq-receipt.html");
  }}
            >
              ${e.t("download_safe")}
            </button>
          </details>` : l}
      ${e.detail.document_text ? n`<details>
            <summary>${e.t("document_text")}</summary>
            <pre>${e.detail.document_text}</pre>
          </details>` : l}
    </section>` : n`<details>
      <summary>${e.t("add_receipt")}</summary>
      ${e.manualForm()}${e.importForm()}${e.imageForm()}
    </details>
    ${et(e, m(e.result))}`;
}
const w = {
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
  confirm_replacement: [
    "Confirm that the smaller package replaced the larger one",
    "Potwierdź, że mniejsze opakowanie zastąpiło większe"
  ],
  queue_ai: [
    "Queue selected items for AI classification",
    "Dodaj zaznaczone pozycje do kolejki klasyfikacji AI"
  ],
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
  future_matches: [
    "Move all past and future matches for the selected retailer codes",
    "Przenieś wszystkie wcześniejsze i przyszłe dopasowania dla wybranych kodów sieci"
  ],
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
  document_layout: [
    "Original receipt layout with unsafe content removed",
    "Układ oryginału po usunięciu niebezpiecznej zawartości"
  ],
  download_safe: ["Download sanitized HTML", "Pobierz oczyszczony HTML"],
  current_price: ["Current retailer price", "Aktualna cena w sieci"],
  observed: ["Observed at", "Zaobserwowano"],
  regular: ["Regular price", "Cena regularna"],
  promotional: ["Promotional price", "Cena promocyjna"],
  ean: ["Barcode", "Kod kreskowy"],
  todo_destination: ["To-do destination", "Docelowa lista zadań"],
  owned: ["Shopping list", "Lista zakupów"],
  todo_provider_limit: [
    "External lists require descriptions and stable item IDs. Unconfirmed writes are never repeated automatically.",
    "Listy zewnętrzne wymagają opisów i stałych identyfikatorów. Niezatwierdzony zapis nie jest automatycznie ponawiany."
  ],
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
  suggestions: ["Suggestions", "Propozycje"],
  loyalty: ["Loyalty cards", "Karty lojalnościowe"],
  settings: ["Settings", "Ustawienia"],
  diagnostics: ["Diagnostics", "Diagnostyka"],
  refresh: ["Refresh", "Odśwież"],
  loading: ["Loading…", "Ładowanie…"],
  empty: ["No results", "Brak wyników"],
  failed: [
    "Operation failed. Check the inputs and try again.",
    "Operacja nie powiodła się. Sprawdź dane i spróbuj ponownie."
  ],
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
  minimum: ["Minimum", "Minimum"],
  maximum: ["Maximum", "Maksimum"],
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
  target: ["Coverage", "Zakres reguły"],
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
  amount_minor: ["Limit", "Limit"],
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
Object.assign(w, {
  shopping: ["Shopping", "Zakupy"],
  accounts: ["Accounts and retailers", "Konta i sieci handlowe"],
  catalog: ["Categories and purchasing groups", "Kategorie i grupy zakupowe"],
  mappings: ["Product mapping", "Mapowanie produktów"],
  rules: ["Rules and exclusions", "Reguły i wykluczenia"],
  lists: ["Shopping lists", "Listy zakupów"],
  intelligence: ["Artificial intelligence", "Sztuczna inteligencja"],
  database: ["Database", "Baza danych"],
  reload: ["Reload panel data", "Wczytaj ponownie dane panelu"],
  synchronize: ["Synchronize", "Synchronizuj"],
  syncing: ["Synchronizing…", "Synchronizowanie…"],
  success: ["Success", "Sukces"],
  partial: ["Partial success", "Częściowy sukces"],
  paused: ["Paused", "Wstrzymano"],
  last_success: ["Last success", "Ostatni sukces"],
  retry_at: ["Retry after", "Ponów po"],
  backoff: ["Error cooldown", "Przerwa po błędzie"],
  rate_limited: ["Retailer request limit", "Limit zapytań sieci"],
  authentication_failure: ["Sign-in required", "Wymagane logowanie"],
  api_failure: ["Retailer error", "Błąd sieci handlowej"],
  database_failure: ["Database error", "Błąd bazy danych"],
  parsing_failure: ["Unexpected response", "Nieoczekiwany format danych"],
  stale: ["Some data may be out of date", "Część danych może być nieaktualna"],
  profile: ["Profile", "Profil"],
  activation: ["Activation", "Aktywacja"],
  trend: ["Spending over time", "Wydatki w czasie"],
  stores: ["Spending by retailer", "Wydatki według sieci"],
  by_category: ["Spending by category", "Wydatki według kategorii"],
  recent: ["Recent receipts", "Ostatnie paragony"],
  upcoming: ["Upcoming purchases · household", "Najbliższe zakupy domowe"],
  expires: ["Expiring within 7 days", "Wygasają w ciągu 7 dni"],
  all: ["View all", "Zobacz wszystkie"],
  month_now: ["This month", "Ten miesiąc"],
  last30: ["Last 30 days", "Ostatnie 30 dni"],
  last90: ["Last 90 days", "Ostatnie 90 dni"],
  last365: ["Last 365 days", "Ostatnie 365 dni"],
  custom: ["Custom dates", "Własny okres"],
  all_accounts: ["All accounts", "Wszystkie konta"],
  all_stores: ["All retailers", "Wszystkie sieci"],
  filters: ["Filters", "Filtry"],
  previous_window: ["vs previous period", "do poprzedniego okresu"],
  monthly_budget: ["Monthly budgets · household", "Budżety miesięczne · dom"],
  details: ["Details", "Szczegóły"],
  no_data: [
    "No purchases in this period. Change the filters or check account sync.",
    "Brak zakupów w tym okresie. Zmień filtry lub sprawdź synchronizację kont."
  ],
  no_budget: ["Set a monthly budget", "Ustaw budżet miesięczny"],
  entries: ["Items", "Pozycje"],
  discount: ["Discount", "Rabat"],
  paid: ["Line paid", "Po rabacie"],
  add_receipt: ["Add a receipt", "Dodaj paragon"],
  frequent: ["Most frequently bought", "Najczęściej kupowane"],
  impact: ["Highest spending", "Największe wydatki"],
  increase: ["Largest increases", "Największe wzrosty cen"],
  decrease: ["Largest decreases", "Największe spadki cen"],
  recent_products: ["Recent purchases", "Ostatnie zakupy"],
  activate: ["Activate", "Aktywuj"],
  eligible: ["Eligible for free activation", "Można aktywować bezpłatnie"],
  unavailable: ["Activation unavailable", "Aktywacja niedostępna"],
  used: ["Used", "Wykorzystany"],
  campaigns: ["Loyalty campaigns", "Akcje lojalnościowe"],
  advanced: ["Advanced settings", "Ustawienia zaawansowane"],
  saved: ["Changes saved", "Zapisano zmiany"],
  show_prices: ["Price history", "Historia cen"],
  receipt_rule: [
    "Open the receipt to manage individual exclusions.",
    "Otwórz paragon, aby ustawić wykluczenia pozycji."
  ],
  no_ai: [
    "Configure an AI Task entity in Home Assistant to enable these options.",
    "Skonfiguruj encję AI Task w Home Assistant, aby włączyć te opcje."
  ],
  all_time: ["All dates", "Cały okres"],
  settings_ha: [
    "Manage accounts and database in Home Assistant",
    "Zarządzaj kontami i bazą w Home Assistant"
  ],
  per_unit: ["Paid per unit", "Zapłacono za jednostkę"],
  unmapped: ["Unmapped", "Bez mapowania"],
  info_lines: [
    "Breakdowns use analyzed line amounts. They can differ from receipt totals.",
    "Podział obejmuje analizowane pozycje. Ich suma może się różnić od kwot paragonów."
  ]
});
Object.assign(w, {
  coupon: ["Coupon", "Kupon"],
  voucher: ["Voucher", "Bon"],
  personal: ["Personal offer", "Oferta indywidualna"],
  deposit: ["Deposit", "Kaucja"],
  correction: ["Correction", "Korekta"],
  shopping_items: ["My list", "Moja lista"],
  needs_action: ["To buy", "Do kupienia"],
  completed: ["Completed", "Kupione"],
  linked: ["Linked", "Powiązano"],
  add_item: ["Add item", "Dodaj produkt"],
  complete_item: ["Mark purchased", "Oznacz jako kupione"],
  restore_item: ["Mark to buy", "Przywróć na listę"],
  recorded: ["Recorded unit price", "Cena jednostkowa"],
  allocated: ["Allocated discount", "Przypisany rabat"],
  visit: ["Purchases", "Zakupy"],
  sync_issue: ["Last recorded error", "Ostatni zapisany błąd"],
  campaign: ["Campaign", "Akcja"],
  current_list: ["Destination list", "Lista docelowa"],
  saved_data: ["Showing stored data", "Wyświetlono zapisane dane"],
  manual: ["Manual", "Ręcznie"],
  weekly: ["Weekly", "Tygodniowo"],
  price_window: ["Latest 30 observations per series", "Ostatnie 30 obserwacji w każdej serii"],
  no_results: ["No matching results", "Brak pasujących wyników"],
  no_mapping: ["No assignment", "Brak przypisania"]
});
Object.assign(w, {
  pcs: ["pcs", "szt."],
  receipt_exclusion: ["Receipt rules and exclusions", "Reguły i wykluczenia paragonu"]
});
Object.assign(w, {
  no_suggestions: [
    "Generate suggestions from purchase history or add an item to My list.",
    "Utwórz propozycje na podstawie historii zakupów lub dodaj produkt w sekcji Moja lista."
  ]
});
Object.assign(w, {
  receipt_details: ["Receipt details", "Szczegóły paragonu"],
  incomplete_receipt: ["Incomplete receipt", "Niekompletny paragon"],
  pending_confirmation: ["Waiting for confirmation", "Oczekuje na potwierdzenie"]
});
Object.assign(w, { new_product: ["New canonical product", "Nowy produkt kanoniczny"], choose: ["Select", "Wybierz"], select_create: ["Create or select existing", "Utwórz lub wybierz istniejący"] });
Object.assign(w, {
  job_web_offers: ["Portal promotions", "Promocje z portalu"],
  web_offer: ["Portal offer", "Oferta z portalu"],
  fiscal_total: ["Fiscal total", "Suma fiskalna"],
  receipt_points: ["Points on this receipt", "Punkty na tym paragonie"],
  pdf_candidate: ["Estimated from PDF text", "Odczyt z tekstu PDF do weryfikacji"],
  job_history: ["Mobile backfill", "Pobierz historię mobilną"],
  job_current: ["Current sync", "Bieżąca synchronizacja"],
  job_repair: ["Repair Lidl receipts", "Napraw paragony Lidl"],
  job_web: ["Portal import", "Import z portalu"],
  pause_history: ["Pause backfill or repair", "Wstrzymaj import lub naprawę"],
  reauth_required: ["Sign in again", "Zaloguj ponownie"],
  connected: ["Connected", "Połączono"],
  dm_login: ["On demand only. In Home Assistant choose Reconfigure → Sign in again.", "Tylko na żądanie. W Home Assistant wybierz Zmień konfigurację → Zaloguj ponownie."],
  portal_login: ["For portal history choose Reconfigure → Import from web portal.", "Aby pobrać historię z portalu, wybierz Zmień konfigurację → Import z portalu."],
  limited: ["Limited history", "Ograniczona historia"],
  partial_history: ["Partial history", "Częściowa historia"],
  amount_known: ["Payment amount known", "Znana kwota płatności"],
  identified: ["Products identified", "Zidentyfikowane produkty"],
  quantities: ["Quantities known", "Znane ilości"],
  known_unit_prices: ["Historical unit prices known", "Znane historyczne ceny jednostkowe"],
  metadata: ["GTINs available", "Dostępne kody GTIN"],
  html: ["Original HTML", "Oryginalny HTML"],
  pdf: ["Original PDF", "Oryginalny PDF"],
  fiscal_json: ["Fiscal JSON", "Fiskalny JSON"],
  source_conflict: ["Source conflict", "Konflikt źródeł"],
  occurrence_only: ["Based on dates only", "Tylko na podstawie dat"],
  inbox: ["Inbox", "Wiadomości"],
  available_rewards: ["Available rewards", "Dostępne nagrody"],
  opening_time: ["Opens", "Otwarcie"],
  closing_time: ["Closes", "Zamknięcie"],
  account_mismatch: ["Account mismatch", "Niezgodność konta"],
  invalid_pagination: ["Uncertain page boundary", "Niepewna granica stron"],
  incomplete: ["Missing receipt details", "Brak szczegółów paragonu"]
});
const ue = qt`
  :host {
    display: block;
    min-height: 100%;
    --paper: var(--card-background-color, #fff);
    --bg: var(--primary-background-color, #f4f6f5);
    --ink: var(--primary-text-color, #182c27);
    --muted: var(--secondary-text-color, #596c67);
    --line: color-mix(in srgb, var(--ink) 13%, var(--paper));
    --brand: #07594c;
    --accent: #159b79;
    --soft: color-mix(in srgb, var(--accent) 10%, var(--paper));
    --link: var(--brand);
    color: var(--ink);
    background: var(--bg);
    font: 14px/1.45 var(--ha-font-family-body, Roboto, Arial, sans-serif);
    font-variant-numeric: tabular-nums;
  }
  :host([dark]) {
    --paper: var(--card-background-color, #20322c);
    --bg: var(--primary-background-color, #182520);
    --ink: var(--primary-text-color, #f0faf6);
    --muted: var(--secondary-text-color, #b7cec5);
    --link: #86cfb2;
    color-scheme: dark;
  }
  * {
    box-sizing: border-box;
    min-width: 0;
  }
  header {
    background: var(--brand);
    color: white;
  }
  header > div,
  main {
    max-width: 1312px;
    margin: auto;
    padding: 0 28px;
  }
  header > div,
  nav,
  .actions,
  .line,
  .row,
  .title,
  .tools,
  .sub,
  .quick {
    display: flex;
    align-items: center;
    gap: 12px;
  }
  header > div {
    height: 66px;
  }
  ha-menu-button:empty:not(:defined) {
    display: none;
  }
  header img {
    width: 37px;
    height: 37px;
    border-radius: 10px;
  }
  h1,
  h2,
  h3,
  p {
    margin: 0;
  }
  h1 {
    font-size: 21px;
    letter-spacing: -0.7px;
    margin-right: 24px;
  }
  h2 {
    font-size: 25px;
    letter-spacing: -0.7px;
  }
  h3 {
    font-size: 16px;
    letter-spacing: -0.25px;
  }
  main {
    padding-bottom: 48px;
  }
  .title,
  .line,
  .row {
    justify-content: space-between;
  }
  .title {
    padding: 24px 0 18px;
    flex-wrap: wrap;
  }
  .tools,
  .actions,
  .sub {
    flex-wrap: wrap;
    gap: 8px;
  }
  .actions,
  .sub {
    margin: 12px 0;
  }
  button,
  select,
  input,
  textarea {
    font: inherit;
    border: 1px solid var(--line);
    border-radius: 8px;
    padding: 8px 12px;
    color: inherit;
    background: var(--paper);
    min-height: 38px;
    max-width: 100%;
  }
  button,
  summary {
    cursor: pointer;
    font-weight: 550;
  }
  button:hover,
  summary:hover {
    color: var(--link);
    background: var(--soft);
  }
  button:disabled {
    opacity: 0.55;
    cursor: default;
  }
  :focus-visible {
    outline: 3px solid #489ee5;
    outline-offset: 1px;
  }
  button.primary,
  .sub [aria-current="page"] {
    background: var(--brand);
    color: white;
    border-color: transparent;
  }
  nav {
    flex: 1;
    gap: 4px;
    height: 100%;
  }
  nav button,
  header button {
    border: 0;
    background: transparent;
    color: #e4f4ef;
    border-radius: 6px;
    white-space: nowrap;
  }
  nav button[aria-current="page"],
  header button:hover {
    background: #ffffff24;
    color: white;
  }
  nav button[aria-current="page"] {
    box-shadow: inset 0 -3px #86cfb2;
  }
  header button {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 7px;
  }
  svg {
    display: block;
    flex-shrink: 0;
  }
  .quick {
    padding: 0 6px 0 12px;
    border: 1px solid var(--line);
    background: var(--paper);
    border-radius: 9px;
    padding-left: 12px;
    gap: 0;
    color: var(--muted);
    margin: 0;
  }
  .quick input::placeholder {
    color: var(--muted);
  }
  .quick input {
    border: 0;
    width: 220px;
    color: var(--ink);
  }
  .quick button,
  .link {
    background: none;
    border: none;
    color: var(--link);
    padding: 4px 6px;
  }
  .link {
    text-align: left;
  }
  .grid,
  .kpis,
  .cards {
    display: grid;
    gap: 16px;
    margin-bottom: 16px;
  }
  .grid {
    grid-template-columns: 1.55fr 1fr;
  }
  .kpis {
    grid-template-columns: repeat(4, 1fr);
  }
  .cards {
    grid-template-columns: repeat(auto-fit, minmax(min(290px, 100%), 1fr));
  }
  section,
  details,
  form,
  .table,
  .kpi {
    background: var(--paper);
    border: 1px solid var(--line);
    border-radius: 13px;
    padding: 19px;
    margin: 12px 0;
    overflow-wrap: anywhere;
  }
  .grid > *,
  .cards > *,
  .kpis > * {
    margin: 0;
  }
  .kpi {
    display: grid;
    grid-template-rows: 34px auto 1fr;
    grid-template-columns: 1fr auto;
    align-items: center;
    text-align: left;
    gap: 4px 8px;
  }
  .kpi strong {
    font-size: clamp(20px, 2vw, 29px);
    letter-spacing: -0.7px;
    grid-column: 1/-1;
  }
  .kpi:first-child {
    background: var(--brand);
    color: white;
    border-color: transparent;
  }
  .kpi:first-child small,
  .kpi:first-child span {
    color: #d0f4e7;
  }
  .kpi span,
  small,
  th,
  label,
  .note {
    font-size: 13px;
    color: var(--muted);
    font-weight: 500;
  }
  .kpi small {
    grid-column: 1/-1;
  }
  .symbol {
    display: inline-grid;
    place-items: center;
    width: 34px;
    height: 34px;
    background: var(--soft);
    border-radius: 10px;
    color: var(--link);
    flex: none;
  }
  .kpi:first-child .symbol {
    background: #ffffff22;
    color: white;
  }
  .row {
    width: 100%;
    padding: 11px 0;
    background: none;
    text-align: left;
    border: none;
    border-top: 1px solid var(--line);
    border-radius: 0;
  }
  .row > span {
    flex: 1;
  }
  .row strong,
  td.num {
    white-space: nowrap;
  }
  small {
    display: block;
    font-weight: 400;
  }
  .line {
    margin-bottom: 13px;
  }
  .line h3 {
    flex: auto;
  }
  .grid section > .table,
  section section,
  details form {
    margin: 0;
    border: none;
    padding: 0;
  }
  form,
  fieldset {
    display: flex;
    align-items: end;
    gap: 10px;
    flex-wrap: wrap;
  }
  label {
    display: grid;
    gap: 5px;
    max-width: 100%;
  }
  label input,
  label select {
    color: var(--ink);
    font-size: 14px;
  }
  input[type="checkbox"] {
    min-height: 18px;
    width: 18px;
    accent-color: var(--brand);
  }
  textarea {
    width: min(600px, 75vw);
  }
  fieldset {
    width: 100%;
    border: 1px solid var(--line);
    border-radius: 8px;
  }
  pre {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .table {
    overflow: auto;
    padding: 0;
  }
  table {
    color: inherit;
    border-collapse: collapse;
    width: 100%;
    font-size: 13px;
  }
  th,
  td {
    text-align: start;
    padding: 11px;
    border-bottom: 1px solid var(--line);
  }
  th {
    background: color-mix(in srgb, var(--ink) 3%, var(--paper));
    font-size: 12px;
  }
  tbody tr:last-child td {
    border-bottom: 0;
  }
  .error {
    color: var(--error-color, #b43c28);
  }
  .note,
  p {
    padding: 9px 0;
  }
  progress {
    width: 100%;
    accent-color: var(--accent);
    height: 12px;
  }
  .plot {
    height: 178px;
    display: flex;
    gap: 6px;
    align-items: stretch;
    margin: 8px 0 18px;
  }
  .axis {
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    text-align: right;
    font-size: 11px;
    color: var(--muted);
    margin-right: 5px;
  }
  .bars {
    flex: 1;
    display: flex;
    align-items: end;
    gap: 3px;
    border-block: 1px solid var(--line);
    position: relative;
  }
  .bars:before {
    content: "";
    position: absolute;
    inset: 25% 0;
    border-block: 1px dashed var(--line);
    pointer-events: none;
  }
  .bars button {
    position: relative;
    flex: 1;
    padding: 0;
    height: 100%;
    border: none;
    background: none;
    display: flex;
    align-items: end;
  }
  .bars i {
    display: block;
    width: 100%;
    background: var(--accent);
    border-radius: 4px 4px 0 0;
    max-width: 50px;
    margin: auto auto 0;
  }
  .bars button:hover i,
  .bars button:focus i {
    background: var(--link);
  }
  .bars small {
    position: absolute;
    top: 103%;
    left: 50%;
    transform: translateX(-50%);
    white-space: nowrap;
    font-size: 11px;
  }
  .breakdown {
    display: flex;
    align-items: center;
    gap: 22px;
  }
  .breakdown > svg {
    width: 34%;
    max-width: 185px;
  }
  .legend {
    flex: 1;
  }
  .legend button {
    font-size: 13px;
    gap: 8px;
    border: 0;
    padding: 5px 0;
  }
  .dot {
    display: inline-block;
    width: 10px;
    height: 10px;
    border-radius: 3px;
    margin-right: 6px;
  }
  progress {
    display: block;
    margin: 10px 0;
  }
  dialog {
    background: var(--paper);
    color: var(--ink);
    width: min(720px, 94%);
    border: 1px solid var(--line);
    border-radius: 14px;
    padding: 20px;
    max-height: 88dvh;
  }
  dialog::backdrop {
    background: #001d177a;
  }
  .pricechart {
    width: 100%;
    height: 160px;
    overflow: visible;
    margin: 12px 0;
  }
  .pricechart circle {
    cursor: pointer;
  }
  .pricechart circle:hover,
  .pricechart circle:focus {
    stroke: var(--ink);
    stroke-width: 3;
  }
  @media (max-width: 1110px) {
    header > div {
      height: auto;
      flex-wrap: wrap;
      padding-top: 9px;
      gap: 5px;
    }
    h1 {
      flex: 1;
    }
    nav {
      order: 5;
      flex: 1 0 100%;
      justify-content: space-between;
      padding: 5px 0;
    }
    nav button {
      padding: 7px;
      font-size: 13px;
    }
    .grid {
      grid-template-columns: 1fr 1fr;
    }
    .kpis {
      grid-template-columns: 1fr 1fr;
    }
    .breakdown {
      gap: 10px;
    }
    header > div,
    main {
      padding-inline: 16px;
    }
    .tools select {
      max-width: 180px;
    }
  }
  @media (max-width: 850px) {
    .grid {
      grid-template-columns: 1fr;
    }
    nav button svg {
      display: none;
    }
  }
  @media (max-width: 650px) {
    header > div,
    main {
      padding-inline: 12px;
    }
    nav {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 2px;
    }
    nav button {
      font-size: 12px;
      padding: 4px 0;
      min-height: 40px;
    }
    .title {
      padding: 15px 0 12px;
      gap: 10px;
    }
    h2 {
      font-size: 22px;
    }
    .quick {
      flex: 1 1 100%;
    }
    .quick input {
      flex: 1;
    }
    .tools {
      width: 100%;
    }
    .tools select {
      max-width: 100%;
      flex: 1;
    }
    .tools select:first-child {
      flex-basis: 100%;
    }
    .kpi,
    section,
    details,
    form {
      padding: 13px;
    }
    .grid,
    .kpis,
    .cards {
      gap: 10px;
      margin-bottom: 10px;
    }
    .kpi {
      display: flex;
      flex-direction: column;
      align-items: start;
    }
    .kpi .symbol {
      display: none;
    }
    .kpi span,
    .kpi small {
      font-size: 12px;
    }
    label {
      flex: 1 1 43%;
    }
    input,
    select {
      width: 100%;
    }
    .bars {
      gap: 2px;
    }
    .responsive table,
    .responsive tbody {
      display: block;
    }
    .responsive thead {
      display: none;
    }
    .responsive tr {
      display: flex;
      flex-wrap: wrap;
      gap: 6px 12px;
      padding: 12px;
      border-bottom: 1px solid var(--line);
      align-items: center;
    }
    .responsive td {
      display: block;
      border: 0;
      padding: 0;
      flex: auto;
      overflow-wrap: anywhere;
    }
    .responsive td:before {
      display: block;
      content: attr(data-label);
      font-size: 11px;
      color: var(--muted);
    }
    .responsive td:first-child {
      flex-basis: 100%;
      font-weight: 600;
    }
  }

  .item-row > span:nth-last-child(2) {
    flex: 0 0 58px;
  }
  .item-row > strong {
    min-width: 85px;
    text-align: right;
  }
  .item-row > .link {
    padding-left: 0;
  }
  .shop .row:first-child,
  .item-row:first-child {
    border-top: none;
  }
  .shop .row input[type="checkbox"] {
    flex: 0 0 20px;
  }
  @media (max-width: 650px) {
    .item-row,
    .shop .row {
      flex-wrap: wrap;
      gap: 8px;
    }
    .item-row > span:first-of-type {
      flex: 1 0 75%;
    }
    .item-row > strong {
      flex: 1;
      text-align: left;
    }
    .shop .row > span:last-of-type { min-width: 120px; }
    .shop .row > span:first-of-type {
      flex: 1 0 80%;
    }
    .item-row small {
      padding-left: 6px;
    }
  }
`;
class he extends D {
  static properties = {
    inbox: { state: !0 },
    extra: { state: !0 },
    selected: { state: !0 },
    hint: { state: !0 },
    notice: { state: !0 },
    scope: { state: !0 },
    period: { state: !0 },
    syncing: { state: !0 },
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
    super(), this.view = "overview", this.inbox = {}, this.extra = {}, this.selected = null, this.notice = this.hint = this.syncing = this.scope = "", this.period = "month_now", this.result = null, this.directory = {}, this.busy = !1, this.error = !1, this.detail = null, this.editor = null, this.offset = 0, this.account = "", this.aiResult = null, this.indexResult = [], this.effective = null, this.manualLines = 1, this.notificationSettings = {}, this.aiPending = !1, this.checked = /* @__PURE__ */ new Set(), this.mappingHistory = [], this.splitRows = [], this.splitSource = "", this.splitOffset = 0, this.splitSelection = /* @__PURE__ */ new Set(), this.similarityRows = [], this.priceResult = null, this.todoDestinations = {}, this.shrinkage = [], this.aiQueue = [], this.aiCounts = {}, this.aiOffset = 0, this.pdfPages = 0, this.priceProducts = [], this.priceBarcode = "", this.splitHistory = [];
  }
  static styles = ue;
  timer;
  statusTimer;
  periodFilters = {};
  zone() {
    return this.hass.config?.time_zone;
  }
  date(t) {
    return Gt(t, this.zone());
  }
  lookup(t, i) {
    if (t === "retailer") return $(i);
    const s = { category: "categories", equivalent: "groups", group: "groups", product: "products", canonical: "products", parent: "categories", member: "members", account: "accounts" }[t];
    return this.directory[s]?.find((a) => a.id === i)?.name ?? this.t(i ? "unknown" : "unmapped");
  }
  targets(t) {
    return t === "retailer" ? this.retailers() : this.directory[t === "category" ? "categories" : t === "equivalent" ? "groups" : t + "s"] ?? [];
  }
  retailers() {
    return [...new Set((this.directory.accounts ?? []).map((t) => t.retailer))].map((t) => ({ id: t, name: $(t) }));
  }
  stale() {
    return this.directory.accounts?.some((t) => t.retailer !== "manual" && (!t.enabled || t.sync?.status !== "success"));
  }
  dates(t) {
    const i = gt(this.zone()), s = new Date(i);
    return t === "month_now" ? s.setUTCDate(1) : s.setUTCDate(s.getUTCDate() - Number(t.slice(4)) + 1), { start: s.toISOString().slice(0, 10), end: i };
  }
  setPeriod(t, i) {
    if (t === "period" ? (this.period = i, i !== "custom" && Object.assign(this.periodFilters, this.dates(i))) : i ? this.periodFilters[t] = i : delete this.periodFilters[t], t === "retailer" && delete this.periodFilters.account, String(this.periodFilters.start) > String(this.periodFilters.end)) {
      this.error = !0;
      return;
    }
    this.filters = { ...this.periodFilters }, this.load();
  }
  toolbar() {
    const t = this.periodFilters;
    return n`<div class="tools">${["period", "retailer", "account"].map((i) => {
      const s = i === "period" ? this.choices(["month_now", "last30", "last90", "last365", "custom"]) : i === "retailer" ? this.retailers() : (this.directory.accounts ?? []).filter((r) => !t.retailer || r.retailer === t.retailer), a = i === "period" ? this.period : t[i] ?? "";
      return n`<select aria-label=${this.t(i === "period" ? "date" : i)} @change=${(r) => this.setPeriod(i, r.target.value)}>
      ${i !== "period" ? n`<option value="" ?selected=${!a}>${this.t(i === "account" ? "all_accounts" : "all_stores")}</option>` : l}
      ${s.map((r) => n`<option value=${r.id} ?selected=${a === r.id}>${r.name}</option>`)}</select>`;
    })}
      ${this.period === "custom" ? ["start", "end"].map((i) => n`<label>${this.t(i)}<input type="date" .value=${String(t[i])} @change=${(s) => this.setPeriod(i, s.target.value)}></label>`) : l}</div>`;
  }
  quick() {
    return n`<form class="quick" @submit=${(t) => {
      const i = this.formData(t).term.trim();
      clearTimeout(this.timer), this.navigate("products", i ? { search: i } : {});
    }}>
      ${H("search")}<input type="search" name="term" autocomplete="off" placeholder=${this.t("search")} aria-label=${this.t("search")} maxlength="191" .value=${String(this.filters.search ?? "")} @input=${(t) => {
      if (this.view !== "products") return;
      const i = t.target.value.trim();
      clearTimeout(this.timer), this.timer = window.setTimeout(() => {
        this.filters = { ...this.filters }, i ? this.filters.search = i : delete this.filters.search, this.offset = 0, this.load();
      }, 320);
    }}><button aria-label=${this.t("search")}>→</button></form>`;
  }
  friendly(t) {
    return this.hass.states[t]?.attributes?.friendly_name ?? t;
  }
  async changeItem(t, i) {
    const s = this.result?.entity;
    if (!(!t || !s || this.busy)) {
      this.busy = !0, this.notice = "";
      try {
        await this.hass.callService("todo", i ? "update_item" : "add_item", { entity_id: s, item: t, ...i ? { status: i } : {} }), this.notice = this.t("saved"), await this.load();
      } catch {
        this.error = !0;
      } finally {
        this.busy = !1;
      }
    }
  }
  owned(t) {
    const i = m(t?.items);
    return n`<form @submit=${async (s) => {
      const a = s.currentTarget, r = this.formData(s).item.trim();
      await this.changeItem(r), this.error || a.reset();
    }}>
      <label>${this.t("name")}<input name="item" required maxlength="191"></label>
      <button class="primary" ?disabled=${!t?.entity || this.busy}>${this.t("add_item")}</button></form>
      <section>${i.length ? i.map((s) => n`<div class="row"><span>${s.name}<small>${this.t(String(s.status))} · ${s.description ?? ""}</small></span>
        <button ?disabled=${this.busy} @click=${() => this.changeItem(String(s.id), s.status === "completed" ? "needs_action" : "completed")}>${this.t(s.status === "completed" ? "restore_item" : "complete_item")}</button></div>`) : this.t("empty")}</section>`;
  }
  async syncAccount(t) {
    this.syncing = t, this.notice = "", this.error = !1;
    try {
      await this.hass.callService("basketiq", "refresh", { account: t }), this.notice = this.t("success");
    } catch {
      this.notice = this.t("sync_failure");
    } finally {
      this.syncing = "", await this.load(!0);
    }
  }
  openReceipt(t) {
    this.view !== "receipts" && this.navigate("receipts", this.filters), this.receipt(t);
  }
  openProduct(t) {
    if (!t.canonical && !t.product && !t.name) {
      this.assign(t);
      return;
    }
    const i = t.canonical ? { product: t.canonical } : typeof t.product == "string" ? { retailer_product: t.product } : { label: t.name, retailer: t.retailer };
    this.navigate("product_detail", i), this.splitSource = String(t.canonical ?? ""), this.splitRows = [], this.splitSelection = /* @__PURE__ */ new Set(), this.selected = { ...t, sample_item: t.sample_item ?? t.id };
  }
  assign(t) {
    this.editor = { ...t, product: typeof t.product == "string" ? t.product : null, kind: "assignment", sample_item: t.sample_item ?? t.id }, this.aiResult = null, this.similarityRows = [], this.updateComplete.then(() => this.renderRoot.querySelector("#assign")?.showModal());
  }
  async load(t = !1) {
    const i = ++this.request;
    this.busy = !0, this.error = !1;
    const s = this.view, a = (r, o = {}) => this.hass.callWS({ type: "basketiq/query", view: r, ...o });
    try {
      if (t || !this.directory.accounts || ["accounts", "diagnostics"].includes(s)) {
        const p = await a("directory");
        if (i !== this.request) return;
        if (this.directory = p, clearTimeout(this.statusTimer), ["accounts", "diagnostics"].includes(s)) {
          const h = p.accounts.map((g) => g.busy ? 5e3 : Date.parse(String(g.sync?.retry_deadline)) - Date.now()).filter((g) => g > 0);
          h.length && (this.statusTimer = window.setTimeout(() => {
            this.view === s && !this.syncing && this.load(!0);
          }, Math.min(...h, 2147483e3) + 100));
        }
        p.accounts.some((h) => h.id === this.account) || (this.account = String(p.accounts.find((h) => h.retailer !== "manual")?.id ?? ""));
      }
      const r = { analytics: "overview", settings: "rules", product_detail: "prices", notifications: "notification_settings", lists: "todo_destinations", intelligence: "mapping" }[s] ?? s, o = { filters: this.filters, sort: this.sort, offset: this.offset, ...s === "budgets" && this.month ? { month: this.month } : {} }, c = {};
      ["categories", "diagnostics", "database", "accounts"].includes(r) || (["coupons", "loyalty"].includes(r) ? this.account && (c.main = a(r, { ...o, account: this.account })) : s !== "product_detail" && (c.main = a(r, o))), r === "overview" && (c.budgets = a("budgets", { month: String(this.filters.end ?? gt(this.zone())).slice(0, 7) }), s === "overview" ? (c.recent = a("receipts", { filters: this.filters, limit: 5 }), c.upcoming = a("upcoming", { filters: this.filters })) : (c.frequent = a("products", { filters: this.filters, sort: "frequent", limit: 5 }), c.impact = a("products", { filters: this.filters, sort: "highest", limit: 5 }))), s === "product_detail" && (c.purchases = a("receipts", o), c.main = a("prices", { ...o, offset: 0, limit: 100 })), ["prices", "analytics"].includes(s) && (c.index = a("price_index", { filters: this.filters }), c.shrinkage = a("shrinkflation", { filters: this.filters, offset: this.offset })), r === "suggestions" && (c.destinations = a("todo_destinations")), ["products", "mapping", "intelligence", "product_detail"].includes(s) && (c.splits = a("split_history")), r === "mapping" && (c.history = a("mapping_history"), Object.keys(this.hass.states).some((p) => p.startsWith("ai_task.")) && (c.queue = this.loadQueue(this.aiOffset, i)));
      const d = await Promise.allSettled(Object.values(c));
      if (i !== this.request) return;
      const u = {};
      d.forEach((p, h) => {
        p.status === "fulfilled" ? u[Object.keys(c)[h]] = p.value : this.error = !0;
      }), this.extra = u, this.result = u.main ?? null, this.shrinkage = m(u.shrinkage), this.indexResult = m(u.index), this.mappingHistory = m(u.history), this.splitHistory = m(u.splits), s === "notifications" && (this.notificationSettings = u.main ?? {}), ["lists", "suggestions"].includes(s) && (this.todoDestinations = (s === "lists" ? u.main : u.destinations) ?? {});
    } catch {
      i === this.request && (this.error = !0);
    } finally {
      i === this.request && (this.busy = !1);
    }
  }
  navigate(t, i = {}, s = "newest") {
    clearTimeout(this.timer), clearTimeout(this.statusTimer), this.view = t, this.hint = this.notice = this.scope = "", this.detail = this.selected = this.editor = this.aiResult = this.effective = this.priceResult = null, this.priceProducts = [], this.offset = 0, this.sort = s, this.extra = {}, this.filters = ["overview", "analytics"].includes(t) ? { ...this.periodFilters } : i, this.checked = /* @__PURE__ */ new Set(), this.result = null, this.load();
  }
  t(t) {
    return w[t]?.[this.hass?.language?.startsWith("pl") ? 1 : 0] ?? t.replaceAll("_", " ");
  }
  firstUpdated() {
    this.filters = this.periodFilters = this.dates(this.period), this.load();
  }
  updated() {
    this.toggleAttribute("dark", this.hass?.themes?.darkMode ?? matchMedia("(prefers-color-scheme: dark)").matches);
  }
  disconnectedCallback() {
    clearTimeout(this.timer), clearTimeout(this.statusTimer), super.disconnectedCallback();
  }
  async loadSplit(t, i = 0) {
    this.error = !1;
    try {
      this.splitRows = await this.hass.callWS({ type: "basketiq/query", view: "split_items", filters: { product: t }, offset: i }), t !== this.splitSource && (this.splitSelection = /* @__PURE__ */ new Set()), this.splitSource = t, this.splitOffset = i;
    } catch {
      this.error = !0;
    }
  }
  splitForm() {
    return n`<details><summary>${this.t("split_product")}</summary>
      <form @submit=${(t) => {
      this.loadSplit(this.formData(t).source);
    }}>
        ${this.select("source", this.directory.products ?? [], this.splitSource, !1)}
        <button>${this.t("split_items")}</button>
      </form>
      ${this.splitRows.length ? n`<ul>${this.splitRows.map((t) => n`<li><label>
        <input type="checkbox" .checked=${this.splitSelection.has(String(t.id))} @change=${(i) => {
      const s = new Set(this.splitSelection);
      i.target.checked ? s.add(String(t.id)) : s.delete(String(t.id)), this.splitSelection = s;
    }}>${[t.purchased, t.account_name, t.name, t.quantity, t.unit, this.value(t.total, "total", String(t.currency ?? ""))].join(" · ")}
      </label></li>`)}</ul>` : l}
      ${this.splitOffset ? n`<button @click=${() => {
      this.loadSplit(this.splitSource, this.splitOffset - 25);
    }}>${this.t("previous")}</button>` : l}
      ${this.splitRows.length === 25 ? n`<button @click=${() => {
      this.loadSplit(this.splitSource, this.splitOffset + 25);
    }}>${this.t("next")}</button>` : l}
      ${this.splitSelection.size ? n`<form @submit=${async (t) => {
      const { destination: i, name: s, future: a } = this.formData(t);
      await this.edit("split", {
        source: this.splitSource,
        items: [...this.splitSelection],
        ...s ? { name: s } : { destination: i },
        future: a === "on"
      }, !1) && (this.splitSelection = /* @__PURE__ */ new Set(), await this.loadSplit(this.splitSource), await this.load());
    }}>
        ${this.select("destination", (this.directory.products ?? []).filter((t) => t.id !== this.splitSource))}
        <label>${this.t("name")}<input name="name" maxlength="191"></label>
        <label><input name="future" type="checkbox">${this.t("future_matches")}</label>
        <button>${this.t("split_product")} (${this.splitSelection.size})</button>
      </form>` : l}
      ${this.splitHistory.length ? n`<h3>${this.t("split_history")}</h3>
        ${this.table(this.splitHistory.map((t) => {
      const i = (a) => this.directory.products?.find((r) => r.id === a)?.name ?? a, s = Object.entries(t.impact ?? {}).map(([a, r]) => {
        const { amount: o, unknown: c } = r;
        return [this.value(o, "total", a), c ? `${c} · ${this.t("unknown")}` : ""].filter(Boolean).join(" + ");
      }).join("; ");
      return { ...t, source: i(t.source), destination: i(t.destination), lines_moved: t.lines, mapped_expenditure: s };
    }), ["stamp", "source", "destination", "lines_moved", "mapped_expenditure", "undone"], {
      action: "undo_split",
      run: async (t) => {
        t.undone || (await this.edit("undo_split", { operation: t.operation }, !1), this.error || (this.splitSource && await this.loadSplit(this.splitSource), await this.load()));
      }
    })}` : l}
    </details>`;
  }
  todoChoices() {
    return [{ id: "owned", name: this.t("owned") }, ...(this.todoDestinations.entities ?? []).filter((t) => t.supported)];
  }
  todoForm() {
    const t = this.todoDestinations.settings ?? {};
    return n`<details><summary>${this.t("todo_destination")}</summary><p>${this.t("todo_provider_limit")}</p>
      ${(this.todoDestinations.entities ?? []).filter((i) => !i.supported).map((i) => n`<p>${i.name} · ${this.t("unsupported")}</p>`)}
      ${["default", "product", "category"].map((i) => n`<form @submit=${(s) => {
      this.edit("todo_destination", { scope: i, ...this.formData(s) });
    }}>
        ${i === "default" ? n`<strong>${this.t(i)}</strong>` : this.select("target", i === "product" ? this.directory.products ?? [] : this.directory.categories ?? [], "", !1)}
        ${this.select("entity", this.todoChoices(), i === "default" ? String(t.default ?? "owned") : "", i !== "default")}
        <button>${this.t("save")}</button>
      </form>`)}
      ${["product", "category"].map((i) => Object.entries(t[i] ?? {}).map(([s, a]) => n`<p>${(i === "product" ? this.directory.products : this.directory.categories)?.find((r) => r.id === s)?.name ?? this.t("unknown")} · ${this.todoChoices().find((r) => r.id === a)?.name ?? this.t("unknown")}</p>`))}
    </details>`;
  }
  async edit(t, i, s = !0) {
    if (!this.busy) {
      this.notice = "", this.aiPending = ["classify", "receipt_image", "explain"].includes(t), this.busy = !0, this.error = !1;
      try {
        const a = await this.hass.callWS({ type: "basketiq/edit", operation: t, data: i });
        return s && (t === "assign" && this.detail && await this.receipt(this.detail), this.editor = null, this.checked = /* @__PURE__ */ new Set(), this.notice = this.t("saved"), await this.load(!0)), a;
      } catch {
        this.error = !0;
      } finally {
        this.aiPending = !1, this.busy = !1;
      }
    }
  }
  async action(t, i = {}) {
    if (this.error = !1, !this.busy) {
      this.busy = !0, this.notice = "";
      try {
        await this.hass.callService("basketiq", t, i), this.notice = this.t("success"), await this.load(!0);
      } catch {
        this.error = !0, this.busy = !1;
      }
    }
  }
  value(t, i = "", s) {
    if (t == null || t === "") return "—";
    if (i === "retailer") return $(t);
    if (i === "unit" && t === "piece") return this.t("pcs");
    if (["category", "parent", "equivalent", "member"].includes(i) && this.targets(i === "parent" ? "category" : i).some((a) => a.id === t)) return String(this.lookup(i, t));
    if (["before", "after", "purchased", "last_purchase", "last_observed", "stamp", "start", "end", "observed", "date", "predicted", "next_purchase", "reference_start", "reference_end", "period"].includes(i)) return this.date(t);
    if (["unit", "destination", "current_list", "write_status"].includes(i)) return String(this.todoChoices().find((a) => a.id === t)?.name ?? this.t(String(t)));
    if (typeof t == "string" && ["quantity", "suggested_quantity", "last_quantity", "old_size", "new_size"].includes(i)) return String(t).replace(".", ",");
    if (typeof t == "boolean") return this.t(t ? "yes" : "no");
    if (typeof t == "object" && "numerator" in t) {
      const a = t;
      return this.value(a.numerator / a.denominator, i, s);
    }
    if (typeof t == "number") {
      if (s === "" && ["amount", "actual_paid", "average_basket", "total", "savings", "known_savings", "price", "last", "min", "max", "median", "average"].includes(i)) return "—";
      if (["old_size", "new_size"].includes(i)) return t.toLocaleString("pl-PL", { maximumFractionDigits: 5 });
      const a = s && !["receipts", "known_totals", "incomplete", "unknown_lines", "utilized_percent", "lines", "observations", "reconciled", "unreconciled", "change_percent"].includes(i);
      return new Intl.NumberFormat("pl-PL", a ? { style: "currency", currency: s, maximumFractionDigits: 2 } : { maximumFractionDigits: 2 }).format(a ? t / 100 : t);
    }
    return ["status", "scope", "kind", "purpose"].includes(i) ? this.t(String(t)) : String(t);
  }
  table(t, i, s) {
    return t.length ? n`<div class="table responsive"><table><thead><tr>
      ${s?.select ? n`<th scope="col">${this.t("selected")}</th>` : l}
      ${i.map((a) => n`<th scope="col">${this.t(a)}</th>`)}
      ${s?.action ? n`<th scope="col">${this.t(s.action)}</th>` : l}
      </tr></thead><tbody>${t.map((a) => n`<tr>
      ${s?.select ? n`<td>${s.select(a) ? n`<input type="checkbox"
        aria-label=${`${this.t("selected")} ${a.name ?? ""}`}
        .checked=${this.checked.has(s.select(a))} @change=${(r) => {
      const o = s.select(a), c = new Set(this.checked);
      r.target.checked ? c.add(o) : c.delete(o), this.checked = c;
    }}>` : l}</td>` : l}
      ${i.map((r) => n`<td data-label=${this.t(r)}>${this.value(a[r], r, s?.money ? String(a.currency || "") : void 0)}</td>`)}
      ${s?.action ? n`<td><button @click=${() => s.run(a)}>${this.t(s.action)}</button></td>` : l}
      </tr>`)}</tbody></table></div>` : n`<p>${this.t("empty")}</p>`;
  }
  select(t, i, s = "", a = !0, r = "any") {
    return n`<label>${this.t(t.replace(/\d+$/, ""))}<select @change=${(o) => {
      t === "scope" && (this.scope = o.target.value);
    }} name=${t} .value=${s} ?required=${!a}>
      ${a ? n`<option value="">${this.t(r)}</option>` : l}
      ${i.map((o) => n`<option .value=${String(o.id)} ?selected=${s === o.id}>${o.name}</option>`)}
    </select></label>`;
  }
  choices(t) {
    return t.map((i) => ({ id: i, name: this.t(i) }));
  }
  formData(t) {
    return t.preventDefault(), Object.fromEntries(new FormData(t.currentTarget));
  }
  filtersForm() {
    const t = this.directory, i = String(this.filters.search ?? "");
    return n`<form @submit=${(s) => {
      const { sort: a, ...r } = this.formData(s);
      this.sort = a || "newest", this.filters = Object.fromEntries(Object.entries(r).filter(([, o]) => o !== "").map(([o, c]) => [o, ["minimum", "maximum"].includes(o) ? T(c) : c])), this.offset = 0, this.editor = null, this.checked = /* @__PURE__ */ new Set(), this.load();
    }}>
      <label>${this.t("search")}<input name="search" .value=${i} maxlength="191"></label>
      ${["start", "end"].map((s) => n`<label>${this.t(s)}<input name=${s} type="date" .value=${String(this.filters[s] ?? "")}></label>`)}
      ${this.select("account", t.accounts ?? [], String(this.filters.account ?? ""))}
      ${this.select("retailer", [...new Set((t.accounts ?? []).map((s) => s.retailer))].map((s) => ({ id: s, name: $(s) })), String(this.filters.retailer ?? ""))}
      <label>${this.t("currency")}<input name="currency" maxlength="3" pattern="[A-Z]{3}" .value=${String(this.filters.currency ?? "")}></label>
      ${this.select("member", t.members ?? [], String(this.filters.member ?? ""))}
      ${this.select("category", t.categories ?? [], String(this.filters.category ?? ""))}
      ${this.select("product", t.products ?? [], String(this.filters.product ?? ""))}
      ${this.select("equivalent", t.groups ?? [], String(this.filters.equivalent ?? ""))}
      ${this.view === "receipts" ? n`${["minimum", "maximum"].map((s) => n`<label>${this.t(s)}
        <input type="number" step="0.01" name=${s} .value=${this.filters[s] != null ? (Number(this.filters[s]) / 100).toFixed(2) : ""}></label>`)}
        ${this.select("sort", this.choices(["newest", "oldest", "highest"]), this.sort, !1)}` : l}
      <button class="primary">${this.t("search")}</button>
    </form>`;
  }
  download(t, i) {
    const s = URL.createObjectURL(new Blob([t], { type: "application/octet-stream" })), a = document.createElement("a");
    a.href = s, a.download = i, a.click(), setTimeout(() => URL.revokeObjectURL(s), 1e3);
  }
  receiptRequest = 0;
  async receipt(t) {
    this.error = !1, this.pdfPages = 0;
    const i = this.request, s = ++this.receiptRequest;
    try {
      const a = await this.hass.callWS({ type: "basketiq/query", view: "receipt", account: t.account, external: t.external });
      i === this.request && s === this.receiptRequest && (this.detail = a, this.editor = null, this.effective = null);
    } catch {
      this.error = !0;
    }
  }
  catalogEditor(t) {
    const i = this.editor?.kind === t ? this.editor : null;
    return n`<form @submit=${(s) => {
      const a = this.formData(s);
      this.edit("catalog", {
        kind: t,
        name: a.name,
        ...i ? { key: i.id } : {},
        ...t === "category" ? { parent: a.parent || null, archived: !!a.archived } : {},
        ...t === "product" ? { category: a.category || null, equivalent: a.equivalent || null } : {}
      });
    }}>
      <label>${this.t(t)}<input name="name" required maxlength="191" .value=${String(i?.name ?? "")}></label>
      ${t === "category" ? n`${this.select("parent", this.directory.categories ?? [], String(i?.parent ?? ""))}
        <label>${this.t("archived")}<input name="archived" type="checkbox" .checked=${!!i?.archived}></label>` : l}
      ${t === "product" ? n`${this.select("category", this.directory.categories ?? [], String(i?.category ?? ""))}
        ${this.select("equivalent", this.directory.groups ?? [], String(i?.equivalent ?? ""))}` : l}
      <button class="primary">${this.t(i ? "save" : "create")}</button>
      ${i ? n`<button type="button" @click=${() => {
      this.editor = null;
    }}>${this.t("close")}</button>` : l}
    </form>`;
  }
  async loadQueue(t, i = this.request) {
    try {
      const s = await this.hass.callWS({ type: "basketiq/query", view: "ai_queue", offset: t });
      i === this.request && (this.aiQueue = s.rows, this.aiCounts = s.counts, this.aiOffset = t);
    } catch {
      i === this.request && (this.error = !0);
    }
  }
  queueForm() {
    const t = Object.keys(this.hass.states).filter((i) => i.startsWith("ai_task."));
    return !t.length || this.view !== "mapping" ? l : n`<details><summary>${this.t("ai_queue")}</summary><p>${this.t("ai_notice")}</p>
      ${this.checked.size ? n`<form @submit=${(i) => {
      const s = this.formData(i);
      this.edit("queue_ai", { entity: s.ai, items: [...this.checked], batch_size: Number(s.batch_size) });
    }}>
        ${this.select("ai", t.map((i) => ({ id: i, name: this.friendly(i) })), "", !1)}
        <label>${this.t("batch_size")}<input type="number" name="batch_size" min="1" max="20" value="5" required></label>
        <button>${this.t("queue_ai")}</button>
      </form>` : l}
      <button @click=${() => {
      this.loadQueue(this.aiOffset);
    }}>${this.t("refresh")}</button>
      ${Object.keys(this.aiCounts).length ? n`<p>${this.t("ai_progress")} · ${Object.entries(this.aiCounts).map(([i, s]) => `${this.t(i)} ${s}`).join(" · ")}</p>` : l}
      ${this.aiOffset > 0 ? n`<button @click=${() => {
      this.loadQueue(this.aiOffset - 25);
    }}>${this.t("previous")}</button>` : l}
      ${this.aiQueue.length === 25 ? n`<button @click=${() => {
      this.loadQueue(this.aiOffset + 25);
    }}>${this.t("next")}</button>` : l}
      ${this.table(this.aiQueue, ["name", "entity", "status", "attempts", "normalized_name", "category", "group", "model_confidence", "explanation"])}
      ${this.aiQueue.filter((i) => ["queued", "running", "failed", "cancelled"].includes(String(i.status))).map((i) => n`
        <button @click=${() => {
      ["queued", "running"].includes(String(i.status)) ? this.edit("cancel_queued_ai", { key: i.id }) : this.edit("queue_ai", { entity: i.entity, items: [i.item], batch_size: i.batch_size });
    }}>
          ${this.t(["queued", "running"].includes(String(i.status)) ? "cancel_ai" : "retry_ai")} · ${i.name}
        </button>`)}
    </details>`;
  }
  mapping(t, i = !1) {
    return n`
      ${i ? l : this.splitForm()}
      ${this.queueForm()}
      ${this.view === "mapping" ? n`<details><summary>${this.t("history")}</summary>
        ${this.table(this.mappingHistory.map((s) => ({ ...s, previous_mapping: this.lookup("product", s.previous), current: this.lookup("product", s.current) })), ["stamp", "previous_mapping", "current"], { action: "undo", run: (s) => {
      this.edit("undo", { change: s.id });
    } })}
      </details>` : l}
      <details><summary>${this.t("product")}</summary>
        ${this.catalogEditor("product")}
        ${this.table(this.directory.products ?? [], ["name", "category", "equivalent"], { action: "edit", run: (s) => {
      this.editor = { ...s, kind: "product" };
    } })}
      </details>
      <details><summary>${this.t("merge_product")}</summary>
        <form @submit=${(s) => {
      this.edit("merge_product", this.formData(s));
    }}>
          ${this.select("source", this.directory.products ?? [], "", !1)}
          ${this.select("destination", this.directory.products ?? [], "", !1)}
          <button>${this.t("merge_product")}</button>
        </form>
      </details>
      ${this.table(t, ["name", "retailer", "occurrences", "canonical_name"], { action: "edit", select: (s) => String(s.sample_item), run: (s) => {
      this.assign(s);
    } })}
      ${this.checked.size ? n`<form @submit=${(s) => {
      const { product: a } = this.formData(s);
      this.edit("assign", { assignments: [...this.checked].map((r) => ({ scope: "item", target: r, canonical: a })) });
    }}>
        ${this.select("product", this.directory.products ?? [], "", !1)}
        <button class="primary">${this.t("bulk_mapping")} (${this.checked.size})</button>
      </form>` : l}
      `;
  }
  mappingDialog() {
    return this.editor?.kind === "assignment" ? n`<dialog id="assign" @close=${() => this.editor = null}>
        <div class="line"><h3>${this.t("mappings")}</h3><button @click=${() => this.editor = null}>${this.t("close")}</button></div>
        <form @submit=${(t) => {
      const i = this.formData(t), a = this.editor[{ item: "sample_item", retailer_product: "product", gtin: "gtin" }[i.scope] ?? ""];
      this.edit("assign", { assignments: [{ scope: i.scope, target: a, canonical: i.product || null }] });
    }}>
          <strong>${this.editor.name}</strong>
          ${this.select("scope", this.choices(["item", ...this.editor.product ? ["retailer_product"] : [], ...this.editor.gtin ? ["gtin"] : []]), "item", !1)}
          ${this.select(
      "product",
      this.directory.products ?? [],
      String(this.editor.canonical ?? this.directory.products?.find((t) => String(t.name).toLowerCase().trim() === String(this.editor?.name).toLowerCase().trim())?.id ?? ""),
      !0,
      "no_mapping"
    )}
          <button class="primary">${this.t("assignments")}</button>
        </form>
        ${this.error ? n`<p class="error" role="alert">${this.t("failed")}</p>` : l}
        <details><summary>${this.t("new_product")}</summary><form @submit=${async (t) => {
      const { name: i, category: s, equivalent: a } = this.formData(t), r = i.trim();
      if (!r) return;
      const o = this.directory.products?.find((d) => String(d.name).toLocaleLowerCase("pl") === r.toLocaleLowerCase("pl")), c = o?.id ?? await this.edit("catalog", { kind: "product", name: r, category: s || null, equivalent: a || null }, !1);
      typeof c == "string" && this.editor && (o || (this.directory = { ...this.directory, products: [...this.directory.products ?? [], { id: c, name: r, category: s, equivalent: a }] }), this.editor = { ...this.editor, canonical: c });
    }}>
        <label>${this.t("name")}<input name="name" required maxlength="191" .value=${String(this.aiResult?.normalized_name ?? "")}></label>
        ${this.select("category", this.directory.categories ?? [], String(this.directory.categories?.find((t) => t.name === this.aiResult?.category)?.id ?? ""), !0, "unmapped")}
        ${this.select("equivalent", this.directory.groups ?? [], String(this.directory.groups?.find((t) => t.name === this.aiResult?.group)?.id ?? ""), !0, "unmapped")}
        <button>${this.t("select_create")}</button></form></details>
        <button @click=${async () => {
      const t = await this.edit("similarity", { item: this.editor?.sample_item }, !1);
      this.similarityRows = t ?? [];
    }}>${this.t("similarity")}</button>
        ${this.table(
      this.similarityRows.map((t) => ({ ...t, reasons: String(t.reasons).split(", ").map((i) => this.t(i)).join(", ") })),
      ["name", "score", "reasons"],
      { action: "choose", run: (t) => {
        this.editor = { ...this.editor, canonical: t.id };
      } }
    )}
        ${this.editor.product ? n`<details><summary>${this.t("package")}</summary>
          <form @submit=${(t) => {
      const i = this.formData(t);
      this.edit("package", { ...i, count: Number(i.count), product: this.editor?.product });
    }}>
            <label>${this.t("size")}<input name="size" required></label>
            ${this.select("unit", this.choices(["g", "kg", "ml", "l", "piece"]), "ml", !1)}
            <label>${this.t("count")}<input type="number" name="count" min="1" max="1000" value="1" required></label>
            <button>${this.t("save")}</button>
          </form>
        </details>` : l}
        ${Object.keys(this.hass.states).some((t) => t.startsWith("ai_task.")) ? n`
          <details><summary>${this.t("ai_classify")}</summary><p>${this.t("ai_notice")}</p>
          <form @submit=${async (t) => {
      const i = this.formData(t);
      this.aiResult = await this.edit("classify", { entity: i.ai, item: this.editor?.sample_item }, !1) ?? null;
    }}>
            ${this.select("ai", Object.keys(this.hass.states).filter((t) => t.startsWith("ai_task.")).map((t) => ({ id: t, name: this.friendly(t) })), "", !1)}
            <button>${this.t("ai_classify")}</button>
          </form>
          ${this.aiResult ? this.table([this.aiResult], ["normalized_name", "category", "group", "model_confidence", "explanation"]) : l}
          </details>` : l}</dialog>` : l;
  }
  budget(t) {
    return n`<form @submit=${(i) => {
      const { month: s } = this.formData(i);
      this.month = s, this.load();
    }}><label>${this.t("date")}<input type="month" name="month" .value=${this.month}></label><button>${this.t("refresh")}</button></form>
    ${this.table(
      t,
      ["name", "currency", "scope", "actual", "remaining", "utilized_percent", "forecast", "daily_allowance", "expected_overspending"],
      { money: !0, action: "edit", run: (i) => {
        this.scope = "", this.editor = i;
      } }
    )}
    <form @submit=${(i) => {
      const { amount: s, threshold: a, ...r } = this.formData(i);
      this.edit("budget", { ...r, amount: T(s), threshold: Number(a) });
    }}>
      ${["name", "currency"].map((i) => n`<label>${this.t(i)}<input name=${i} .value=${String(this.editor?.[i] ?? (i === "name" ? "Budżet domowy" : "PLN"))} ?required=${i !== "target"}></label>`)}
      ${this.select("scope", this.choices(["household", "category", "equivalent", "product", "member", "retailer"]), String(this.scope || this.editor?.scope || "household"), !1)}
      ${(this.scope || this.editor?.scope || "household") !== "household" ? this.select("target", this.targets(String(this.scope || this.editor?.scope)), String(this.editor?.target ?? ""), !1) : l}
      <label>${this.t("period")}<input type="month" name="period" .value=${String(this.editor?.period ?? "")}></label>
      <label>${this.t("amount")}<input name="amount" type="number" min="0.01" step="0.01" .value=${this.editor?.amount ? (Number(this.editor.amount) / 100).toFixed(2) : ""} required></label>
      <label>${this.t("threshold")}<input name="threshold" type="number" min="1" max="100" .value=${String(this.editor?.threshold ?? 80)} required></label>
      <button class="primary">${this.t("save")}</button>
    </form>`;
  }
  imageForm() {
    const t = Object.keys(this.hass.states).filter((i) => i.startsWith("ai_task."));
    return t.length ? n`<details><summary>${this.t("receipt_image")}</summary><p>${this.t("image_notice")}</p>
      <form @submit=${async (i) => {
      const { ai: s, source: a } = this.formData(i);
      this.aiResult = await this.edit("receipt_image", { entity: s, source: a }, !1) ?? null;
    }}>
        ${this.select("ai", t.map((i) => ({ id: i, name: this.friendly(i) })), "", !1)}
        <label>${this.t("source")}<input name="source" placeholder="media-source://media_source/local/receipt.jpg" maxlength="512" required></label>
        <button>${this.t("receipt_image")}</button>
      </form>
      ${this.aiResult?.draft ? n`
        ${this.aiResult.valid ? l : n`<p class="error">${this.t("correct_draft")}</p>`}
        <form @submit=${(i) => {
      this.edit("import", { ...this.formData(i), format: "json" }).then(() => {
        this.error || (this.aiResult = null);
      });
    }}>
          <label>${this.t("review_receipt")}<textarea name="source" rows="10" maxlength="500000" required .value=${String(this.aiResult.draft)}></textarea></label>
          <button>${this.t("import")}</button>
        </form>` : l}
    </details>` : l;
  }
  manualForm() {
    return n`<details><summary>${this.t("manual_receipt")}</summary><form @submit=${(t) => {
      const i = this.formData(t), s = Array.from({ length: this.manualLines }, (a, r) => ({
        name: i[`name${r}`],
        quantity: i[`quantity${r}`],
        unit: i[`unit${r}`],
        total: T(i[`total${r}`]),
        refund: i[`refund${r}`] === "on"
      }));
      this.edit("import", { format: "json", source: JSON.stringify({
        external: i.external,
        purchased: i.purchased,
        currency: i.currency.toUpperCase(),
        total: T(i.total),
        items: s
      }) });
    }}>
      <label>${this.t("external")}<input name="external" maxlength="191" required></label>
      <label>${this.t("date")}<input type="datetime-local" name="purchased" required></label>
      <label>${this.t("currency")}<input name="currency" value="PLN" maxlength="3" pattern="[A-Za-z]{3}" required></label>
      <label>${this.t("total")}<input type="number" step="0.01" name="total" required></label>
      ${Array.from({ length: this.manualLines }, (t, i) => n`
        <fieldset><legend>${this.t("item")} ${i + 1}</legend>
          <label>${this.t("name")}<input name=${`name${i}`} maxlength="191" required></label>
          <label>${this.t("quantity")}<input name=${`quantity${i}`} value="1" required></label>
          ${this.select(`unit${i}`, this.choices(["piece", "g", "kg", "ml", "l"]), "piece", !1)}
          <label>${this.t("amount")}<input type="number" step="0.01" name=${`total${i}`} required></label>
          <label>${this.t("refund")}<input type="checkbox" name=${`refund${i}`}></label>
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
      const { equivalent: i, enabled: s } = this.formData(t);
      this.edit("rule", { scope: "equivalent", target: i, purpose: "todo_complete", enabled: s === "enabled" });
    }}>
        ${this.select("equivalent", this.directory.groups ?? [], "", !1)}
        ${this.select("enabled", this.choices(["enabled", "excluded"]), "excluded", !1)}
        <button>${this.t("save")}</button>
      </form>
    </details><details><summary>${this.t("automation")}</summary>
      <form @submit=${(t) => {
      const i = this.formData(t);
      this.edit("automation", {
        equivalent: i.equivalent,
        add_enabled: !!i.add_enabled,
        lead_days: Number(i.lead_days),
        minimum_confidence: Number(i.minimum_confidence)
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
    const t = Object.keys(this.hass.states).filter((c) => c.startsWith("notify.")), i = [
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
    ], s = this.notificationSettings, a = s.thresholds ?? {}, r = Object.keys(this.hass.states).filter((c) => c.startsWith("script.")), o = s.entities ?? [s.entity];
    return n`<details><summary>${this.t("notifications")}</summary><form @submit=${(c) => {
      const d = this.formData(c);
      this.edit("notification_settings", {
        entities: t.filter((u) => d[u] === "on"),
        scripts: r.filter((u) => d[u] === "on"),
        grouped: d.grouped === "on",
        thresholds: {
          price: Number(d.price_threshold),
          spending: Number(d.spending_threshold),
          repeat_days: Number(d.repeat_days),
          coupon_days: Number(d.coupon_days)
        },
        cooldown: Number(d.cooldown),
        quiet_start: d.quiet_start,
        quiet_end: d.quiet_end,
        snooze_until: d.snooze_until,
        kinds: i.filter((u) => d[u] === "on")
      });
    }}>
        <fieldset><legend>${this.t("recipients")}</legend>${t.map((c) => n`<label>${this.friendly(c)}
          <input type="checkbox" name=${c} .checked=${o.includes(c)}></label>`)}</fieldset>
        ${r.length ? n`<fieldset><legend>${this.t("notify_scripts")}</legend>${r.map((c) => n`<label>${this.friendly(c)}
          <input type="checkbox" name=${c} .checked=${(s.scripts ?? []).includes(c)}></label>`)}</fieldset>` : l}
        <label>${this.t("grouped")}<input type="checkbox" name="grouped" .checked=${!!s.grouped}></label>
        ${[["price_threshold", "price", 20, 1e3], ["spending_threshold", "spending", 100, 1e3], ["repeat_days", "repeat_days", 4, 90], ["coupon_days", "coupon_days", 1, 30]].map(
      ([c, d, u, p]) => n`<label>${this.t(String(c))}<input name=${c} type="number" min="1" max=${p}
            .value=${String(a[String(d)] ?? u)} required></label>`
    )}
        <label>${this.t("cooldown")}<input type="number" min="0" max="1440" name="cooldown" .value=${String(s.cooldown ?? 0)} required></label>
        ${["quiet_start", "quiet_end"].map((c) => n`<label>${this.t(c)}<input type="time" name=${c} .value=${String(s[c] ?? "")}></label>`)}
        <label>${this.t("snooze_until")}<input type="date" name="snooze_until" .value=${String(s.snooze_until ?? "")}></label>
        <fieldset><legend>${this.t("notifications")}</legend>${i.map((c) => n`<label>${this.t(c)}
          <input type="checkbox" name=${c} .checked=${(s.kinds ?? []).includes(c)}></label>`)}</fieldset>
        <button class="primary">${this.t("save")}</button>
      </form></details>`;
  }
  couponFilter() {
    return n`<details><summary>${this.t("coupon_auto")}</summary><p>${this.t("coupon_auto_note")}</p>
      <form @submit=${(t) => {
      const { account: i, enabled: s } = this.formData(t);
      this.edit("rule", {
        scope: i ? "account" : "household",
        target: i || "household",
        purpose: "coupon_auto",
        enabled: s === "inherit" ? null : s === "enabled"
      });
    }}>
        ${this.select("account", this.directory.accounts ?? [])}
        ${this.select("enabled", this.choices(["enabled", "excluded", "inherit"]), "enabled", !1)}
        <button>${this.t("save")}</button>
      </form>
      ${Object.entries({ product: "products", group: "groups", category: "categories" }).map(([t, i]) => n`
        <form @submit=${(s) => {
      const a = this.formData(s);
      this.edit("rule", { scope: t, target: a[t], purpose: "coupon_auto", enabled: a.enabled === "enabled" });
    }}>
          ${this.select(t, this.directory[i] ?? [], "", !1)}
          ${this.select("enabled", this.choices(["enabled", "excluded"]), "enabled", !1)}
          <button>${this.t("save")}</button>
        </form>`)}
    </details>`;
  }
  aiAnalysis() {
    const t = Object.keys(this.hass.states).filter((i) => i.startsWith("ai_task."));
    return t.length ? n`<details><summary>${this.t("ai_analysis")}</summary><p>${this.t("ai_analysis_notice")}</p>
      <form @submit=${async (i) => {
      const { ai: s, period: a } = this.formData(i);
      this.aiResult = await this.edit("explain", { entity: s, period: a }, !1) ?? null;
    }}>
        ${this.select("ai", t.map((i) => ({ id: i, name: this.friendly(i) })), "", !1)}
        ${this.select("period", this.choices(["week", "month"]), "week", !1)}
        <button>${this.t("ai_analysis")}</button>
      </form>
      ${this.aiResult?.explanation ? n`<p>${this.aiResult.explanation}</p>` : l}
      ${this.aiResult?.facts ? this.table(
      this.aiResult.facts.comparison ?? [],
      ["currency", "previous_period", "current", "change_percent"],
      { money: !0, run: () => {
      } }
    ) : l}
    </details>` : l;
  }
  content() {
    const t = Array.isArray(this.result) ? this.result : [], i = this.result;
    switch (this.view) {
      case "overview":
      case "analytics":
        return n`${ce(this, i ?? {})}
          ${this.view === "analytics" ? n`<details><summary>${this.t("details")}</summary>
          ${this.table(i?.currency_totals ?? [], ["currency", "actual_paid", "known_savings", "receipts", "average_basket", "median_basket", "incomplete"], { money: !0, run: () => {
        } })}
          ${this.table(i?.expenditure ?? [], ["currency", "product_expenditure", "analyzed_expenditure", "excluded_expenditure", "returns", "unknown_lines"], { money: !0, run: () => {
        } })}
          ${this.table(i?.reconciliation ?? [], ["currency", "reconciled", "unreconciled"])}
          ${this.view === "analytics" ? this.aiAnalysis() : l}
          ${this.view === "analytics" ? n`<h3>${this.t("comparison")}</h3>
            ${this.table(i?.comparison ?? [], ["currency", "reference_start", "reference_end", "previous_period", "current", "change_percent"], { money: !0, run: () => {
        } })}` : l}
          ${this.view === "analytics" ? ["daily", "weekly", "monthly", "annual"].map((s) => n`
            <details><summary>${this.t(s)}</summary>${this.table(i?.[s] ?? [], ["period", "currency", "actual_paid", "receipts"], { money: !0, run: () => {
        } })}</details>`) : l}
          ${this.view === "analytics" ? ["category", "retailer", "member", "product", "adjustments"].map((s) => n`
            <h3>${this.t(s)}</h3>${this.table(m(i?.[s]).map((a) => ({ ...a, target: this.lookup(s, a.target) })), [s === "adjustments" ? "kind" : "target", "currency", "amount"], { money: !0, run: () => {
        } })}`) : l}</details>` : l}`;
      case "receipts":
        return de(this);
      case "products":
        return n`${At(this, t)}${this.splitForm()}<details><summary>${this.t("mappings")}</summary>${this.mapping(t, !0)}</details>`;
      case "product_detail":
        return n`<section><h3>${this.selected?.canonical_name || this.selected?.name}</h3><small>${this.selected?.name}</small>
        <div class="actions"><button @click=${() => this.assign(this.selected)}>${this.t("mapping")}</button>
        ${this.selected?.canonical ? n`<button @click=${() => {
          this.scope = "product", this.view = "settings", this.editor = { target: this.selected?.canonical }, this.load();
        }}>${this.t("rules")}</button>` : l}
        ${this.directory.accounts?.some((s) => s.retailer === "biedronka" && s.enabled) ? n`<button @click=${() => {
          this.priceBarcode = String(this.selected?.gtin ?? ""), this.navigate("prices", this.filters);
        }}>${this.t("current_price")}</button>` : l}</div></section>
        ${le(this, t)}${t.length ? l : n`<p>${this.t("insufficient_evidence")}</p>`}
        ${this.splitForm()}<h3>${this.t("receipts")}</h3>${et(this, m(this.extra.purchases))}`;
      case "mapping":
        return this.mapping(t);
      case "categories":
        return n`
        <details><summary>${this.t("merge_category")}</summary>
          <form @submit=${(s) => {
          this.edit("merge_category", this.formData(s));
        }}>
            ${this.select("source", this.directory.categories ?? [], "", !1)}
            ${this.select("destination", this.directory.categories ?? [], "", !1)}
            <button>${this.t("merge_category")}</button>
          </form>
        </details>
        ${this.catalogEditor("category")}
        ${this.table(this.directory.categories ?? [], ["name", "parent", "archived"], { action: "edit", run: (s) => {
          this.editor = { ...s, kind: "category" };
        } })}
        ${this.catalogEditor("group")}
        ${this.table(this.directory.groups ?? [], ["name"], { action: "edit", run: (s) => {
          this.editor = { ...s, kind: "group" };
        } })}`;
      case "coupons":
        return n`${se(this, t)}${this.couponFilter()}
        ${this.editor ? n`<dialog id="coupon" @close=${() => this.editor = null}><button @click=${() => this.editor = null}>${this.t("close")}</button><h3>${this.editor.title}</h3>${this.error ? n`<p role="alert" class="error">${this.t("failed")}</p>` : l}
          ${this.table(m(this.editor.matches).map((s) => ({ ...s, key: s.target, target: this.lookup(String(s.scope), s.target) })), ["scope", "target"], {
          action: "remove",
          run: (s) => {
            this.edit("coupon_link", { coupon: this.editor?.id, scope: s.scope, target: s.key, enabled: !1 });
          }
        })}
          ${Object.entries({ product: "products", group: "groups", category: "categories" }).map(([s, a]) => n`
            <form @submit=${(r) => {
          const o = this.formData(r);
          this.edit("coupon_link", { coupon: this.editor?.id, scope: s, target: o[s], enabled: !0 });
        }}>
              ${this.select(s, this.directory[a] ?? [], "", !1)}<button>${this.t("coupon_link")}</button>
            </form>`)}
        </dialog>` : l}`;
      case "loyalty":
        return i ? n`${this.table([i], ["card", "balance"])}${this.table(m(i.opening_hours), ["date", "opening_time", "closing_time"])}<h3>${this.t("campaigns")}</h3>
      <div class="cards">${m(i.campaigns).map((s) => n`<section><h3>${s.name}</h3><p>${s.headline}</p>${this.t("balance")} · ${this.value(s.balance)}<small>${this.date(s.end_on)}</small>${this.table([s], ["available_rewards", "remaining"])}</section>`)}</div>` : n`<p>${this.t("empty")}</p>`;
      case "prices":
        return oe(this, t);
      case "budgets":
        return this.budget(t);
      case "predictions":
        return n`<p>${this.t("model")}</p>
        ${this.table(
          t,
          ["name", "unit", "last_purchase", "last_quantity", "typical_interval_days", "daily_consumption_estimate", "next_purchase", "suggested_quantity", "status", "confidence", "purchase_days", "seasonal_years"],
          { action: "stock_override", run: (s) => {
            s.status !== "occurrence_only" && (this.editor = s);
          } }
        )}
        ${this.editor?.group ? n`<form @submit=${(s) => {
          const a = this.formData(s);
          this.edit("stock_override", {
            equivalent: this.editor?.group,
            unit: this.editor?.unit,
            quantity: a.quantity || null,
            interval: a.interval ? Number(a.interval) : null
          });
        }}>
          <strong>${this.editor.name} · ${this.editor.unit}</strong>
          <label>${this.t("stock_override")}<input name="quantity" inputmode="decimal"></label>
          <label>${this.t("interval")}<input name="interval" type="number" min="1" max="366"></label>
          <button>${this.t("save")}</button>
        </form>` : l}`;
      case "shopping_items":
        return this.owned(i ?? {});
      case "suggestions":
        return re(this, t);
      case "accounts":
      case "diagnostics":
        return ie(this);
      case "database":
        return n`<section><button @click=${() => {
          this.action("export");
        }}>${this.t("export")}</button><p><a style="color:var(--link)" href="/config/integrations/integration/basketiq">${this.t("settings_ha")} →</a></p></section>`;
      case "notifications":
        return this.notificationForm();
      case "lists":
        return n`${this.todoForm()}${this.automationForm()}`;
      case "intelligence":
        return Object.keys(this.hass.states).some((s) => s.startsWith("ai_task.")) ? n`${this.aiAnalysis()}${this.imageForm()}${this.mapping(t)}` : n`<p>${this.t("no_ai")}</p>`;
      case "settings":
        return n`<p>${this.t("receipt_rule")}</p>
        <form @submit=${(s) => {
          const { enabled: a, ...r } = this.formData(s);
          this.edit("rule", { ...r, enabled: a === "inherit" ? null : a === "enabled" });
        }}>
          ${this.select("scope", this.choices(["product", "equivalent", "category", "account", "retailer"]), this.scope || "category", !1)}
          ${this.select("target", this.targets(this.scope || "category"), String(this.editor?.target ?? ""), !1)}
          ${this.select("purpose", this.choices(["spending", "budgets", "frequency", "inventory", "predictions", "todo", "prices", "index", "notifications", "restricted", "ai"]), "spending", !1)}
          ${this.select("enabled", this.choices(["enabled", "excluded", "inherit"]), "excluded", !1)}
          <button class="primary">${this.t("save")}</button>
        </form>
        ${this.table(t.map((s) => ({ ...s, target: this.lookup(String(s.scope), s.target) })), ["scope", "target", "purpose", "included"])}`;
    }
  }
  render() {
    const t = ["receipts", "products", "product_detail", "mapping", "coupons", "prices", "predictions", "suggestions", "settings", "intelligence", "shopping_items"].includes(this.view) && !this.detail, i = tt(this.view);
    return n`<header><div><ha-menu-button .hass=${this.hass} .narrow=${this.narrow}></ha-menu-button><img src="/basketiq_static/icon.png" alt=""><h1>BasketIQ</h1>
      <nav aria-label="BasketIQ">${Yt.map((s) => St(this, s, !0))}</nav>
      <button title=${this.t("reload")} aria-label=${this.t("reload")} @click=${() => {
      this.load(!0);
    }} ?disabled=${this.busy}>${H("reload")}</button></div></header>
      <main aria-busy=${this.busy}>
        <div class="title"><h2>${this.t(i)}</h2>${["overview", "analytics"].includes(this.view) ? this.toolbar() : l}
        ${["overview", "products"].includes(this.view) ? this.quick() : l}</div>
        ${ee(this)}
        ${["receipts", "products", "mapping", "prices", "predictions"].includes(this.view) && !this.detail ? n`<details><summary>${this.t("filters")} · ${this.filters.start ? this.date(this.filters.start) : this.t("all_time")} ${this.filters.end ? this.date(this.filters.end) : ""} ${this.filters.retailer ? $(this.filters.retailer) : ""} ${this.filters.category ? this.lookup("category", this.filters.category) : ""} ${this.filters.account ? this.lookup("account", this.filters.account) : ""}</summary>${this.filtersForm()}</details>` : l}
        ${this.mappingDialog()}
        ${this.notice ? n`<p role="status">${this.notice}</p>` : l}
        ${["coupons", "loyalty"].includes(this.view) ? n`<form @change=${(s) => {
      this.account = s.target.value, this.offset = 0, this.load();
    }}>${this.select("account", (this.directory.accounts ?? []).filter((s) => s.retailer !== "manual"), this.account, !1)}</form>` : l}
        ${this.error ? n`<p class="error" role="alert">${this.t("failed")}</p>` : l}
        ${this.busy ? n`<p role="status">${this.t("loading")}</p>` : l}
        ${this.aiPending ? n`<button @click=${() => {
      this.hass.callWS({ type: "basketiq/edit", operation: "cancel_ai", data: {} });
    }}>${this.t("cancel_ai")}</button>` : l}
        ${!this.busy || this.result ? this.content() : l}
        ${t && (this.offset > 0 || m(this.result).length >= 25 || m(this.extra.purchases).length >= 25 || m(this.result?.items).length >= 25) ? n`<div class="actions">
          <button ?disabled=${!this.offset || this.busy} @click=${() => {
      this.offset -= 25, this.load();
    }}>${this.t("previous")}</button>
          <button ?disabled=${(this.view === "product_detail" ? m(this.extra.purchases) : m(this.result)).length < 25 && m(this.result?.items).length < 25 || this.busy} @click=${() => {
      this.offset += 25, this.load();
    }}>${this.t("next")}</button>
        </div>` : l}
      </main>`;
  }
}
customElements.define("basketiq-panel", he);
export {
  he as BasketPanel
};
