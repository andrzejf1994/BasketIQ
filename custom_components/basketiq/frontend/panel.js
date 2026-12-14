const L = globalThis, J = L.ShadowRoot && (L.ShadyCSS === void 0 || L.ShadyCSS.nativeShadow) && "adoptedStyleSheets" in Document.prototype && "replace" in CSSStyleSheet.prototype, X = /* @__PURE__ */ Symbol(), rt = /* @__PURE__ */ new WeakMap();
let _t = class {
  constructor(e, i, s) {
    if (this._$cssResult$ = !0, s !== X) throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");
    this.cssText = e, this.t = i;
  }
  get styleSheet() {
    let e = this.o;
    const i = this.t;
    if (J && e === void 0) {
      const s = i !== void 0 && i.length === 1;
      s && (e = rt.get(i)), e === void 0 && ((this.o = e = new CSSStyleSheet()).replaceSync(this.cssText), s && rt.set(i, e));
    }
    return e;
  }
  toString() {
    return this.cssText;
  }
};
const Ot = (t) => new _t(typeof t == "string" ? t : t + "", void 0, X), Dt = (t, ...e) => {
  const i = t.length === 1 ? t[0] : e.reduce((s, a, r) => s + ((o) => {
    if (o._$cssResult$ === !0) return o.cssText;
    if (typeof o == "number") return o;
    throw Error("Value passed to 'css' function must be a 'css' function result: " + o + ". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.");
  })(a) + t[r + 1], t[0]);
  return new _t(i, t, X);
}, Rt = (t, e) => {
  if (J) t.adoptedStyleSheets = e.map((i) => i instanceof CSSStyleSheet ? i : i.styleSheet);
  else for (const i of e) {
    const s = document.createElement("style"), a = L.litNonce;
    a !== void 0 && s.setAttribute("nonce", a), s.textContent = i.cssText, t.appendChild(s);
  }
}, ot = J ? (t) => t : (t) => t instanceof CSSStyleSheet ? ((e) => {
  let i = "";
  for (const s of e.cssRules) i += s.cssText;
  return Ot(i);
})(t) : t;
const { is: Ct, defineProperty: Mt, getOwnPropertyDescriptor: Et, getOwnPropertyNames: Nt, getOwnPropertySymbols: Tt, getPrototypeOf: Lt } = Object, H = globalThis, ct = H.trustedTypes, Ut = ct ? ct.emptyScript : "", Wt = H.reactiveElementPolyfillSupport, q = (t, e) => t, K = { toAttribute(t, e) {
  switch (e) {
    case Boolean:
      t = t ? Ut : null;
      break;
    case Object:
    case Array:
      t = t == null ? t : JSON.stringify(t);
  }
  return t;
}, fromAttribute(t, e) {
  let i = t;
  switch (e) {
    case Boolean:
      i = t !== null;
      break;
    case Number:
      i = t === null ? null : Number(t);
      break;
    case Object:
    case Array:
      try {
        i = JSON.parse(t);
      } catch {
        i = null;
      }
  }
  return i;
} }, vt = (t, e) => !Ct(t, e), lt = { attribute: !0, type: String, converter: K, reflect: !1, useDefault: !1, hasChanged: vt };
Symbol.metadata ??= /* @__PURE__ */ Symbol("metadata"), H.litPropertyMetadata ??= /* @__PURE__ */ new WeakMap();
let S = class extends HTMLElement {
  static addInitializer(e) {
    this._$Ei(), (this.l ??= []).push(e);
  }
  static get observedAttributes() {
    return this.finalize(), this._$Eh && [...this._$Eh.keys()];
  }
  static createProperty(e, i = lt) {
    if (i.state && (i.attribute = !1), this._$Ei(), this.prototype.hasOwnProperty(e) && ((i = Object.create(i)).wrapped = !0), this.elementProperties.set(e, i), !i.noAccessor) {
      const s = /* @__PURE__ */ Symbol(), a = this.getPropertyDescriptor(e, s, i);
      a !== void 0 && Mt(this.prototype, e, a);
    }
  }
  static getPropertyDescriptor(e, i, s) {
    const { get: a, set: r } = Et(this.prototype, e) ?? { get() {
      return this[i];
    }, set(o) {
      this[i] = o;
    } };
    return { get: a, set(o) {
      const c = a?.call(this);
      r?.call(this, o), this.requestUpdate(e, c, s);
    }, configurable: !0, enumerable: !0 };
  }
  static getPropertyOptions(e) {
    return this.elementProperties.get(e) ?? lt;
  }
  static _$Ei() {
    if (this.hasOwnProperty(q("elementProperties"))) return;
    const e = Lt(this);
    e.finalize(), e.l !== void 0 && (this.l = [...e.l]), this.elementProperties = new Map(e.elementProperties);
  }
  static finalize() {
    if (this.hasOwnProperty(q("finalized"))) return;
    if (this.finalized = !0, this._$Ei(), this.hasOwnProperty(q("properties"))) {
      const i = this.properties, s = [...Nt(i), ...Tt(i)];
      for (const a of s) this.createProperty(a, i[a]);
    }
    const e = this[Symbol.metadata];
    if (e !== null) {
      const i = litPropertyMetadata.get(e);
      if (i !== void 0) for (const [s, a] of i) this.elementProperties.set(s, a);
    }
    this._$Eh = /* @__PURE__ */ new Map();
    for (const [i, s] of this.elementProperties) {
      const a = this._$Eu(i, s);
      a !== void 0 && this._$Eh.set(a, i);
    }
    this.elementStyles = this.finalizeStyles(this.styles);
  }
  static finalizeStyles(e) {
    const i = [];
    if (Array.isArray(e)) {
      const s = new Set(e.flat(1 / 0).reverse());
      for (const a of s) i.unshift(ot(a));
    } else e !== void 0 && i.push(ot(e));
    return i;
  }
  static _$Eu(e, i) {
    const s = i.attribute;
    return s === !1 ? void 0 : typeof s == "string" ? s : typeof e == "string" ? e.toLowerCase() : void 0;
  }
  constructor() {
    super(), this._$Ep = void 0, this.isUpdatePending = !1, this.hasUpdated = !1, this._$Em = null, this._$Ev();
  }
  _$Ev() {
    this._$ES = new Promise((e) => this.enableUpdating = e), this._$AL = /* @__PURE__ */ new Map(), this._$E_(), this.requestUpdate(), this.constructor.l?.forEach((e) => e(this));
  }
  addController(e) {
    (this._$EO ??= /* @__PURE__ */ new Set()).add(e), this.renderRoot !== void 0 && this.isConnected && e.hostConnected?.();
  }
  removeController(e) {
    this._$EO?.delete(e);
  }
  _$E_() {
    const e = /* @__PURE__ */ new Map(), i = this.constructor.elementProperties;
    for (const s of i.keys()) this.hasOwnProperty(s) && (e.set(s, this[s]), delete this[s]);
    e.size > 0 && (this._$Ep = e);
  }
  createRenderRoot() {
    const e = this.shadowRoot ?? this.attachShadow(this.constructor.shadowRootOptions);
    return Rt(e, this.constructor.elementStyles), e;
  }
  connectedCallback() {
    this.renderRoot ??= this.createRenderRoot(), this.enableUpdating(!0), this._$EO?.forEach((e) => e.hostConnected?.());
  }
  enableUpdating(e) {
  }
  disconnectedCallback() {
    this._$EO?.forEach((e) => e.hostDisconnected?.());
  }
  attributeChangedCallback(e, i, s) {
    this._$AK(e, s);
  }
  _$ET(e, i) {
    const s = this.constructor.elementProperties.get(e), a = this.constructor._$Eu(e, s);
    if (a !== void 0 && s.reflect === !0) {
      const r = (s.converter?.toAttribute !== void 0 ? s.converter : K).toAttribute(i, s.type);
      this._$Em = e, r == null ? this.removeAttribute(a) : this.setAttribute(a, r), this._$Em = null;
    }
  }
  _$AK(e, i) {
    const s = this.constructor, a = s._$Eh.get(e);
    if (a !== void 0 && this._$Em !== a) {
      const r = s.getPropertyOptions(a), o = typeof r.converter == "function" ? { fromAttribute: r.converter } : r.converter?.fromAttribute !== void 0 ? r.converter : K;
      this._$Em = a;
      const c = o.fromAttribute(i, r.type);
      this[a] = c ?? this._$Ej?.get(a) ?? c, this._$Em = null;
    }
  }
  requestUpdate(e, i, s, a = !1, r) {
    if (e !== void 0) {
      const o = this.constructor;
      if (a === !1 && (r = this[e]), s ??= o.getPropertyOptions(e), !((s.hasChanged ?? vt)(r, i) || s.useDefault && s.reflect && r === this._$Ej?.get(e) && !this.hasAttribute(o._$Eu(e, s)))) return;
      this.C(e, i, s);
    }
    this.isUpdatePending === !1 && (this._$ES = this._$EP());
  }
  C(e, i, { useDefault: s, reflect: a, wrapped: r }, o) {
    s && !(this._$Ej ??= /* @__PURE__ */ new Map()).has(e) && (this._$Ej.set(e, o ?? i ?? this[e]), r !== !0 || o !== void 0) || (this._$AL.has(e) || (this.hasUpdated || s || (i = void 0), this._$AL.set(e, i)), a === !0 && this._$Em !== e && (this._$Eq ??= /* @__PURE__ */ new Set()).add(e));
  }
  async _$EP() {
    this.isUpdatePending = !0;
    try {
      await this._$ES;
    } catch (i) {
      Promise.reject(i);
    }
    const e = this.scheduleUpdate();
    return e != null && await e, !this.isUpdatePending;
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
    let e = !1;
    const i = this._$AL;
    try {
      e = this.shouldUpdate(i), e ? (this.willUpdate(i), this._$EO?.forEach((s) => s.hostUpdate?.()), this.update(i)) : this._$EM();
    } catch (s) {
      throw e = !1, this._$EM(), s;
    }
    e && this._$AE(i);
  }
  willUpdate(e) {
  }
  _$AE(e) {
    this._$EO?.forEach((i) => i.hostUpdated?.()), this.hasUpdated || (this.hasUpdated = !0, this.firstUpdated(e)), this.updated(e);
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
  shouldUpdate(e) {
    return !0;
  }
  update(e) {
    this._$Eq &&= this._$Eq.forEach((i) => this._$ET(i, this[i])), this._$EM();
  }
  updated(e) {
  }
  firstUpdated(e) {
  }
};
S.elementStyles = [], S.shadowRootOptions = { mode: "open" }, S[q("elementProperties")] = /* @__PURE__ */ new Map(), S[q("finalized")] = /* @__PURE__ */ new Map(), Wt?.({ ReactiveElement: S }), (H.reactiveElementVersions ??= []).push("2.1.2");
const Y = globalThis, dt = (t) => t, U = Y.trustedTypes, ut = U ? U.createPolicy("lit-html", { createHTML: (t) => t }) : void 0, kt = "$lit$", k = `lit$${Math.random().toFixed(9).slice(2)}$`, wt = "?" + k, It = `<${wt}>`, x = document, D = () => x.createComment(""), R = (t) => t === null || typeof t != "object" && typeof t != "function", tt = Array.isArray, Ht = (t) => tt(t) || typeof t?.[Symbol.iterator] == "function", B = `[ 	
\f\r]`, P = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, ht = /-->/g, pt = />/g, w = RegExp(`>|${B}(?:([^\\s"'>=/]+)(${B}*=${B}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`, "g"), mt = /'/g, gt = /"/g, zt = /^(?:script|style|textarea|title)$/i, xt = (t) => (e, ...i) => ({ _$litType$: t, strings: e, values: i }), n = xt(1), V = xt(2), j = /* @__PURE__ */ Symbol.for("lit-noChange"), l = /* @__PURE__ */ Symbol.for("lit-nothing"), ft = /* @__PURE__ */ new WeakMap(), z = x.createTreeWalker(x, 129);
function St(t, e) {
  if (!tt(t) || !t.hasOwnProperty("raw")) throw Error("invalid template strings array");
  return ut !== void 0 ? ut.createHTML(e) : e;
}
const Ft = (t, e) => {
  const i = t.length - 1, s = [];
  let a, r = e === 2 ? "<svg>" : e === 3 ? "<math>" : "", o = P;
  for (let c = 0; c < i; c++) {
    const d = t[c];
    let u, p, h = -1, g = 0;
    for (; g < d.length && (o.lastIndex = g, p = o.exec(d), p !== null); ) g = o.lastIndex, o === P ? p[1] === "!--" ? o = ht : p[1] !== void 0 ? o = pt : p[2] !== void 0 ? (zt.test(p[2]) && (a = RegExp("</" + p[2], "g")), o = w) : p[3] !== void 0 && (o = w) : o === w ? p[0] === ">" ? (o = a ?? P, h = -1) : p[1] === void 0 ? h = -2 : (h = o.lastIndex - p[2].length, u = p[1], o = p[3] === void 0 ? w : p[3] === '"' ? gt : mt) : o === gt || o === mt ? o = w : o === ht || o === pt ? o = P : (o = w, a = void 0);
    const y = o === w && t[c + 1].startsWith("/>") ? " " : "";
    r += o === P ? d + It : h >= 0 ? (s.push(u), d.slice(0, h) + kt + d.slice(h) + k + y) : d + k + (h === -2 ? c : y);
  }
  return [St(t, r + (t[i] || "<?>") + (e === 2 ? "</svg>" : e === 3 ? "</math>" : "")), s];
};
class C {
  constructor({ strings: e, _$litType$: i }, s) {
    let a;
    this.parts = [];
    let r = 0, o = 0;
    const c = e.length - 1, d = this.parts, [u, p] = Ft(e, i);
    if (this.el = C.createElement(u, s), z.currentNode = this.el.content, i === 2 || i === 3) {
      const h = this.el.content.firstChild;
      h.replaceWith(...h.childNodes);
    }
    for (; (a = z.nextNode()) !== null && d.length < c; ) {
      if (a.nodeType === 1) {
        if (a.hasAttributes()) for (const h of a.getAttributeNames()) if (h.endsWith(kt)) {
          const g = p[o++], y = a.getAttribute(h).split(k), f = /([.?@])?(.*)/.exec(g);
          d.push({ type: 1, index: r, name: f[2], strings: y, ctor: f[1] === "." ? Zt : f[1] === "?" ? Kt : f[1] === "@" ? Vt : F }), a.removeAttribute(h);
        } else h.startsWith(k) && (d.push({ type: 6, index: r }), a.removeAttribute(h));
        if (zt.test(a.tagName)) {
          const h = a.textContent.split(k), g = h.length - 1;
          if (g > 0) {
            a.textContent = U ? U.emptyScript : "";
            for (let y = 0; y < g; y++) a.append(h[y], D()), z.nextNode(), d.push({ type: 2, index: ++r });
            a.append(h[g], D());
          }
        }
      } else if (a.nodeType === 8) if (a.data === wt) d.push({ type: 2, index: r });
      else {
        let h = -1;
        for (; (h = a.data.indexOf(k, h + 1)) !== -1; ) d.push({ type: 7, index: r }), h += k.length - 1;
      }
      r++;
    }
  }
  static createElement(e, i) {
    const s = x.createElement("template");
    return s.innerHTML = e, s;
  }
}
function A(t, e, i = t, s) {
  if (e === j) return e;
  let a = s !== void 0 ? i._$Co?.[s] : i._$Cl;
  const r = R(e) ? void 0 : e._$litDirective$;
  return a?.constructor !== r && (a?._$AO?.(!1), r === void 0 ? a = void 0 : (a = new r(t), a._$AT(t, i, s)), s !== void 0 ? (i._$Co ??= [])[s] = a : i._$Cl = a), a !== void 0 && (e = A(t, a._$AS(t, e.values), a, s)), e;
}
class Bt {
  constructor(e, i) {
    this._$AV = [], this._$AN = void 0, this._$AD = e, this._$AM = i;
  }
  get parentNode() {
    return this._$AM.parentNode;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  u(e) {
    const { el: { content: i }, parts: s } = this._$AD, a = (e?.creationScope ?? x).importNode(i, !0);
    z.currentNode = a;
    let r = z.nextNode(), o = 0, c = 0, d = s[0];
    for (; d !== void 0; ) {
      if (o === d.index) {
        let u;
        d.type === 2 ? u = new E(r, r.nextSibling, this, e) : d.type === 1 ? u = new d.ctor(r, d.name, d.strings, this, e) : d.type === 6 && (u = new Qt(r, this, e)), this._$AV.push(u), d = s[++c];
      }
      o !== d?.index && (r = z.nextNode(), o++);
    }
    return z.currentNode = x, a;
  }
  p(e) {
    let i = 0;
    for (const s of this._$AV) s !== void 0 && (s.strings !== void 0 ? (s._$AI(e, s, i), i += s.strings.length - 2) : s._$AI(e[i])), i++;
  }
}
class E {
  get _$AU() {
    return this._$AM?._$AU ?? this._$Cv;
  }
  constructor(e, i, s, a) {
    this.type = 2, this._$AH = l, this._$AN = void 0, this._$AA = e, this._$AB = i, this._$AM = s, this.options = a, this._$Cv = a?.isConnected ?? !0;
  }
  get parentNode() {
    let e = this._$AA.parentNode;
    const i = this._$AM;
    return i !== void 0 && e?.nodeType === 11 && (e = i.parentNode), e;
  }
  get startNode() {
    return this._$AA;
  }
  get endNode() {
    return this._$AB;
  }
  _$AI(e, i = this) {
    e = A(this, e, i), R(e) ? e === l || e == null || e === "" ? (this._$AH !== l && this._$AR(), this._$AH = l) : e !== this._$AH && e !== j && this._(e) : e._$litType$ !== void 0 ? this.$(e) : e.nodeType !== void 0 ? this.T(e) : Ht(e) ? this.k(e) : this._(e);
  }
  O(e) {
    return this._$AA.parentNode.insertBefore(e, this._$AB);
  }
  T(e) {
    this._$AH !== e && (this._$AR(), this._$AH = this.O(e));
  }
  _(e) {
    this._$AH !== l && R(this._$AH) ? this._$AA.nextSibling.data = e : this.T(x.createTextNode(e)), this._$AH = e;
  }
  $(e) {
    const { values: i, _$litType$: s } = e, a = typeof s == "number" ? this._$AC(e) : (s.el === void 0 && (s.el = C.createElement(St(s.h, s.h[0]), this.options)), s);
    if (this._$AH?._$AD === a) this._$AH.p(i);
    else {
      const r = new Bt(a, this), o = r.u(this.options);
      r.p(i), this.T(o), this._$AH = r;
    }
  }
  _$AC(e) {
    let i = ft.get(e.strings);
    return i === void 0 && ft.set(e.strings, i = new C(e)), i;
  }
  k(e) {
    tt(this._$AH) || (this._$AH = [], this._$AR());
    const i = this._$AH;
    let s, a = 0;
    for (const r of e) a === i.length ? i.push(s = new E(this.O(D()), this.O(D()), this, this.options)) : s = i[a], s._$AI(r), a++;
    a < i.length && (this._$AR(s && s._$AB.nextSibling, a), i.length = a);
  }
  _$AR(e = this._$AA.nextSibling, i) {
    for (this._$AP?.(!1, !0, i); e !== this._$AB; ) {
      const s = dt(e).nextSibling;
      dt(e).remove(), e = s;
    }
  }
  setConnected(e) {
    this._$AM === void 0 && (this._$Cv = e, this._$AP?.(e));
  }
}
class F {
  get tagName() {
    return this.element.tagName;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  constructor(e, i, s, a, r) {
    this.type = 1, this._$AH = l, this._$AN = void 0, this.element = e, this.name = i, this._$AM = a, this.options = r, s.length > 2 || s[0] !== "" || s[1] !== "" ? (this._$AH = Array(s.length - 1).fill(new String()), this.strings = s) : this._$AH = l;
  }
  _$AI(e, i = this, s, a) {
    const r = this.strings;
    let o = !1;
    if (r === void 0) e = A(this, e, i, 0), o = !R(e) || e !== this._$AH && e !== j, o && (this._$AH = e);
    else {
      const c = e;
      let d, u;
      for (e = r[0], d = 0; d < r.length - 1; d++) u = A(this, c[s + d], i, d), u === j && (u = this._$AH[d]), o ||= !R(u) || u !== this._$AH[d], u === l ? e = l : e !== l && (e += (u ?? "") + r[d + 1]), this._$AH[d] = u;
    }
    o && !a && this.j(e);
  }
  j(e) {
    e === l ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, e ?? "");
  }
}
class Zt extends F {
  constructor() {
    super(...arguments), this.type = 3;
  }
  j(e) {
    this.element[this.name] = e === l ? void 0 : e;
  }
}
class Kt extends F {
  constructor() {
    super(...arguments), this.type = 4;
  }
  j(e) {
    this.element.toggleAttribute(this.name, !!e && e !== l);
  }
}
class Vt extends F {
  constructor(e, i, s, a, r) {
    super(e, i, s, a, r), this.type = 5;
  }
  _$AI(e, i = this) {
    if ((e = A(this, e, i, 0) ?? l) === j) return;
    const s = this._$AH, a = e === l && s !== l || e.capture !== s.capture || e.once !== s.once || e.passive !== s.passive, r = e !== l && (s === l || a);
    a && this.element.removeEventListener(this.name, this, s), r && this.element.addEventListener(this.name, this, e), this._$AH = e;
  }
  handleEvent(e) {
    typeof this._$AH == "function" ? this._$AH.call(this.options?.host ?? this.element, e) : this._$AH.handleEvent(e);
  }
}
class Qt {
  constructor(e, i, s) {
    this.element = e, this.type = 6, this._$AN = void 0, this._$AM = i, this.options = s;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  _$AI(e) {
    A(this, e);
  }
}
const Gt = Y.litHtmlPolyfillSupport;
Gt?.(C, E), (Y.litHtmlVersions ??= []).push("3.3.3");
const Jt = (t, e, i) => {
  const s = i?.renderBefore ?? e;
  let a = s._$litPart$;
  if (a === void 0) {
    const r = i?.renderBefore ?? null;
    s._$litPart$ = a = new E(e.insertBefore(D(), r), r, void 0, i ?? {});
  }
  return a._$AI(t), a;
};
const et = globalThis;
class O extends S {
  constructor() {
    super(...arguments), this.renderOptions = { host: this }, this._$Do = void 0;
  }
  createRenderRoot() {
    const e = super.createRenderRoot();
    return this.renderOptions.renderBefore ??= e.firstChild, e;
  }
  update(e) {
    const i = this.render();
    this.hasUpdated || (this.renderOptions.isConnected = this.isConnected), super.update(e), this._$Do = Jt(i, this.renderRoot, this.renderOptions);
  }
  connectedCallback() {
    super.connectedCallback(), this._$Do?.setConnected(!0);
  }
  disconnectedCallback() {
    super.disconnectedCallback(), this._$Do?.setConnected(!1);
  }
  render() {
    return j;
  }
}
O._$litElement$ = !0, O.finalized = !0, et.litElementHydrateSupport?.({ LitElement: O });
const Xt = et.litElementPolyfillSupport;
Xt?.({ LitElement: O });
(et.litElementVersions ??= []).push("4.2.2");
const m = (t) => Array.isArray(t) ? t : [], M = (t) => typeof t == "object" && t && "numerator" in t ? Number(t.numerator) / Number(t.denominator) : Number(t);
function T(t) {
  const [e, i = ""] = t.replace(",", ".").split(".");
  if (!/^-?\d+(?:[.,]\d{1,2})?$/.test(t)) throw Error("Invalid currency amount");
  return Number(e + i.padEnd(2, "0"));
}
function $t(t) {
  return new Intl.DateTimeFormat("sv-SE", { timeZone: t }).format(/* @__PURE__ */ new Date());
}
function Yt(t, e) {
  const i = String(t ?? "");
  return /^\d{4}-\d\d-\d\d/.test(i) ? /[Zz]$|[+-]\d\d:?\d\d$/.test(i) && Number.isFinite(Date.parse(i)) ? new Intl.DateTimeFormat("pl-PL", {
    timeZone: e,
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit"
  }).format(new Date(i)) : i.slice(0, 10).split("-").reverse().join(".") + (i.length > 10 ? " " + i.slice(11, 16) : "") : i || "—";
}
function $(t) {
  return {
    lidl_plus: "Lidl Plus",
    biedronka: "Biedronka",
    rossmann: "Rossmann",
    dm: "dm",
    action: "Action",
    zabka: "Żabka",
    kaufland: "Kaufland",
    manual: "Zakupy ręczne"
  }[String(t)] ?? String(t ?? "—");
}
const te = {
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
}, W = (t) => n`<svg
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
    <path d=${te[t]} />
  </svg>`;
function ee(t) {
  const e = t.directory.categories ?? [], i = /* @__PURE__ */ new Map(), s = /* @__PURE__ */ new Set();
  for (const r of e) {
    const o = String(r.parent ?? ""), c = i.get(o) ?? [];
    if (c.push(r), i.set(o, c), String(r.name).toLocaleLowerCase().includes(t.categoryTerm)) {
      let d = r;
      for (; d && !s.has(d.id); ) {
        s.add(d.id);
        const u = d.parent;
        d = e.find((p) => p.id === u);
      }
    }
  }
  function a(r) {
    return n`<ul>${i.get(r)?.filter((o) => s.has(o.id)).map((o) => {
      const c = String(o.id), d = n`<button @click=${() => t.editor = { ...o, kind: "category" }}>${t.t("edit")}</button>
      <button @click=${() => {
        confirm(t.t("delete_category") + " " + o.name + "?") && t.edit("category_delete", { key: c });
      }}>${t.t("remove_record")}</button>`;
      return n`<li>${i.has(c) ? n`<details ?open=${!!t.categoryTerm}><summary>${o.name}</summary>${d}${a(c)}</details>` : n`${o.name} ${d}`}</li>`;
    })}</ul>`;
  }
  return n`<label>${t.t("find_category")}<input type="search" .value=${t.categoryTerm}
    @input=${(r) => t.categoryTerm = r.target.value.toLocaleLowerCase()}></label>${a("")}`;
}
function Q(t, e = {}) {
  const i = ["action", "biedronka", "dm", "kaufland", "lidl_plus", "rossmann", "zabka", "manual"].map((a) => ({ id: a, name: $(a) })), s = Object.entries(e.candidates ?? {});
  return n`<form @submit=${(a) => {
    const r = t.formData(a);
    t.edit("name_mapping", { name: e.label ?? r.name, retailer: e.retailer ?? r.retailer, category: r.category });
  }}>
    ${e.label ? n`<strong>${e.label} · ${$(e.retailer)}</strong>` : n`
      <label>${t.t("name")}<input name="name" required maxlength="191"></label>
      ${t.select("retailer", i, "", !1)}`}
    ${s.map(([a, r]) => n`<span>${t.lookup("category", a)} × ${r}</span>`)}
    ${ie(e.suggestions).map((a) => n`<span>${t.t("similarity")} · ${t.lookup("category", a)}</span>`)}
    <label>${t.t("category")}<select name="category" required>
      <option value="">${t.t("choose")}</option>
      ${(t.directory.categories ?? []).filter((a) => !a.archived).map((a) => n`<option value=${a.id} ?selected=${a.id === e.category}>${a.name} ${a.parent ? " · " + t.lookup("category", a.parent) : ""}</option>`)}
    </select></label>
    <button>${t.t("save_mapping")}</button>
  </form>`;
}
function ie(t) {
  return Array.isArray(t) ? t : [];
}
function se(t) {
  const e = t.extra.names ?? {}, i = m(e.records), s = e.progress ?? {}, a = ["action", "biedronka", "dm", "kaufland", "lidl_plus", "rossmann", "zabka", "manual"].map((o) => ({ id: o, name: $(o) })), r = (o) => {
    t.nameOffset = o, t.load();
  };
  return n`<details><summary>${t.t("name_mappings")}</summary>
    <p>${Object.entries(e.migration ?? {}).map(([o, c]) => n`${t.t("stat_" + o)} · ${c} `)}</p>
    <button @click=${() => {
    t.edit("reclassify", {});
  }} ?disabled=${t.busy}>${t.t("reclassify")}</button>
    <button @click=${() => {
    t.load();
  }}>${t.t("refresh")}</button>
    <p>${Object.entries(s).filter(([o]) => o !== "cursor").map(([o, c]) => n`${t.t("stat_" + o)} · ${o === "status" ? t.t(String(c)) : c} `)}</p>
    <details><summary>${t.t("create")}</summary>${Q(t)}</details>
    <form @submit=${(o) => {
    t.nameFilters = Object.fromEntries(Object.entries(t.formData(o)).filter(([, c]) => c)), r(0);
  }}>
    <label><input type="checkbox" name="conflicts">${t.t("stat_conflicts")}</label>
    <input type="search" name="search" placeholder=${t.t("search")} maxlength="191">
    ${t.select("retailer", a, "")}${t.select("category", t.directory.categories ?? [], "")}
    <button>${t.t("search")}</button></form>
    ${i.map((o) => n`<div class="row"><span>${o.label} · ${$(o.retailer)}<small>${t.lookup("category", o.category)}</small></span>
       <button @click=${() => t.editor = { ...o, kind: "name" }}>${t.t("edit")}</button>
       ${o.canonical ? n`<button @click=${() => {
    confirm(t.t("remove_record") + " " + o.label + "?") && t.edit("name_mapping", { name: o.label, retailer: o.retailer, category: null });
  }}>${t.t("remove_record")}</button>` : l}</div>
       ${t.editor?.kind === "name" && t.editor.id === o.id ? Q(t, o) : l}`)}
    <button ?disabled=${t.nameOffset === 0} @click=${() => r(t.nameOffset - 25)}>${t.t("previous")}</button>
    <button ?disabled=${i.length < 25} @click=${() => r(t.nameOffset + 25)}>${t.t("next")}</button>
  </details>`;
}
const jt = [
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
], ae = ["overview", "receipts", "products", "analytics", "coupons", "shopping", "settings"], ne = {
  categories: "catalog",
  mapping: "mappings",
  settings: "rules",
  product_detail: "product"
};
function it(t) {
  return jt.includes(t) ? "settings" : ["product_detail", "prices"].includes(t) ? "products" : t === "loyalty" ? "coupons" : ["predictions", "suggestions", "shopping_items"].includes(t) ? "shopping" : t;
}
function At(t, e, i = !1) {
  const s = i ? { settings: "accounts", shopping: "suggestions" }[e] ?? e : e;
  return n`<button
    aria-current=${(i ? it(t.view) : t.view) === e ? "page" : "false"}
    @click=${() => t.navigate(s)}
  >
    ${i ? W(e) : l}${t.t(i ? e : ne[e] ?? e)}
  </button>`;
}
function re(t) {
  const e = {
    products: ["products", "prices"],
    settings: jt,
    coupons: ["coupons", "loyalty"],
    shopping: ["suggestions", "shopping_items", "predictions"]
  }[it(t.view)];
  return e ? n`<div class="sub">${e.map((i) => At(t, i))}</div>` : l;
}
function G(t, e) {
  return e.map((i) => {
    const s = i.price, a = typeof s == "object" ? s?.amount ?? s?.value : s, r = i.image ?? (Array.isArray(i.images) ? i.images[0] : null);
    return n`<div class="row">
      ${typeof r == "string" && /^https:\/\/([a-z0-9-]+\.)*action\.(com|eu)\//i.test(r) ? n`<a href=${r} target="_blank" rel="noopener noreferrer">${t.t("catalog_image")} ↗</a>` : l}
      <span>${i.name ?? i.title ?? i.code}<small>${typeof i.category == "string" ? i.category : ""}</small></span>
      <b>${a ?? "—"} ${s?.currency ?? i.currency ?? ""}</b></div>`;
  });
}
function oe(t, e, i) {
  const s = String(e.id);
  if (e.retailer === "action") {
    const a = e.weekly ?? {};
    return n`<small>${t.t("action_login")}</small>
      <form @submit=${async (r) => {
      const o = t.formData(r).external, c = await t.edit("action_search", { account: s, external: o }, !1);
      c && (t.inbox = { ...t.inbox, [s]: m(c.products) });
    }}>
        <input name="external" required maxlength="191" aria-label=${t.t("action_search")}>
        <button ?disabled=${i}>${t.t("action_search")}</button>
      </form>
      ${s in t.inbox ? n`<h4>${t.t("catalog_price")}</h4>${G(t, t.inbox[s])}` : l}
      ${["current", "upcoming"].map((r) => m(a[r]).length ? n`
        <details><summary>${t.t("week_" + r)} · ${t.date(a.stamp)}</summary>
        ${G(t, m(a[r]))}</details>` : l)}`;
  }
  return n`${"gift" in e ? n`
    <p>${t.t("reward_settings")}</p>
    <button ?disabled=${i} @click=${() => t.edit("gift_status", { account: s })}>${t.t("gift_status")}</button>
    <form @submit=${(a) => {
    const r = t.formData(a).external;
    t.edit("scratch_status", r ? { account: s, external: r } : { account: s });
  }}>
      <input name="external" maxlength="191" placeholder=${t.t("lottery_id")} aria-label=${t.t("lottery_id")}>
      <button ?disabled=${i}>${t.t("scratch_status")}</button>
    </form>
    ${["gift", "scratch"].map((a) => m(e[a]).map((r) => {
    const o = a === "gift" ? "open_gift" : "reveal_scratch";
    return n`<p>${t.t(a)} · ${r.id} ${r.blocked ? t.t(String(r.blocked)) : n`
        <button ?disabled=${i || m(e.actions).some((c) => c.kind === a && ["pending", "confirmed"].includes(String(c.state)) && c.external === r.id)}
          @click=${() => t.edit(o, { account: s, external: r.id })}>${t.t(o)}</button>`}</p>`;
  }))}` : l}
    ${m(e.actions).map((a) => n`<small>${t.t(String(a.kind))} · ${t.t(a.state === "pending" ? "pending_confirmation" : String(a.state))}
      ${a.state === "blocked" ? t.t(String(a.decision)) : t.date(a.confirmed ?? a.requested)}</small>`)}`;
}
function ce(t) {
  const e = (t.directory.accounts ?? []).filter((i) => i.retailer !== "manual");
  return n`<div class="cards">
      ${e.map((i) => {
    const s = i.sync ?? {}, a = s.last_error, r = t.syncing === i.id || i.busy, o = Date.parse(String(s.retry_deadline)) > Date.now();
    return n`<section>
          <div class="line">
            <h3>${i.name}</h3>
            <b>${t.t(r ? "syncing" : i.enabled ? String(s.status ?? "pending") : "paused")}</b>
          </div>
          ${Object.entries(i.jobs ?? {}).map(([c, d]) => {
      const u = d;
      return n`<p>${t.t("job_" + c)} · ${t.t(String(u.status ?? "pending"))} ${u.count ?? ""} ${u.expected != null ? "/ " + u.expected : ""} ${u.auth ? t.t(String(u.auth)) : ""}</p>`;
    })}
          ${oe(t, i, !!r || !i.enabled || o || t.busy)}
          ${i.retailer === "dm" ? n`<small>${t.t("dm_login")}</small>` : l}
          ${["lidl_plus", "biedronka"].includes(String(i.retailer)) ? n`<small>${t.t("portal_login")}</small>` : l}
          ${Object.entries(s.features ?? {}).map(([c, d]) => {
      const u = d;
      return n`<div class="row">
              <span>${t.t(c === "history" ? "job_history" : c)}<small>${t.t("last_success")} · ${t.date(u.last_success)}</small></span
              >${t.t(String(u.status))}
            </div>`;
    })}
          ${a ? n`<p>
                ${t.t("sync_issue")} · ${t.t(String(a.category))} · ${t.t(String(a.stage))} · ${a.code}
                · ${a.exception} · ${a.duration_ms} ms
              </p>` : l}
          ${o ? n`<p>
                ${t.t(String(s.retry_reason))} · ${t.t("retry_at")} ${t.date(s.retry_deadline)}
              </p>` : l}
          <button
            class="primary"
            ?disabled=${!!t.syncing || !!r || !i.enabled || o}
            @click=${() => t.syncAccount(String(i.id))}
          >
            ${t.t("synchronize")}
          </button>
          <button ?disabled=${!!r || !i.enabled || o} @click=${() => t.edit("history", { account: i.id })}>${t.t("job_history")}</button>
          ${i.retailer === "lidl_plus" ? n`<button ?disabled=${!!r || !i.enabled} @click=${() => t.edit("repair", { account: i.id })}>${t.t("job_repair")}</button>` : l}
          ${r ? n`<button @click=${() => t.edit("pause_history", { account: i.id })}>${t.t("pause_history")}</button>` : l}
          ${i.retailer === "biedronka" ? n`<button @click=${async () => {
      const c = await t.edit("inbox", { account: i.id }, !1);
      t.inbox = { ...t.inbox, [String(i.id)]: m(c) };
    }}>${t.t("inbox")}</button>
          ${(t.inbox[String(i.id)] ?? []).map((c) => n`<p><b>${c.title}</b> ${c.message}</p>`)}` : l}
        </section>`;
  })}
    </div>
    <a style="color:var(--link)" href="/config/integrations/integration/basketiq"
      >${t.t("settings_ha")} →</a
    >`;
}
function le(t, e) {
  const i = t.directory.accounts?.find((s) => s.id === t.account);
  return e.length ? [...new Set(e.map((s) => String(s.status)))].map(
    (s) => n`<h3>${$(i?.retailer)} · ${t.t(s)}</h3>
            <div class="cards">
              ${e.filter((a) => a.status === s).map((a) => {
      const r = a.metadata ?? {}, o = a.free === !0 && (!a.end || Date.parse(String(a.end)) > Date.now()) && (!a.start || Date.parse(String(a.start)) <= Date.now()) && s === "available" && i?.enabled && i.activation && a.external !== "*";
      return n`<section>
                    <small>${t.t(String(a.kind))} · ${i?.name}</small>
                    <h3>${a.title || "—"}</h3>
                    <p>${t.t("end")} · ${t.date(a.end)}</p>
                    ${r.description ? n`<p>${r.description}</p>` : l}
                    ${r.points != null ? n`<p>${t.t("points")} · ${r.points}</p>` : l}
                    ${r.blocked ? n`<small>${t.t(String(r.blocked))}</small>` : s === "available" && r.verified_zero !== !0 ? n`<small>${t.t("unknown_cost")}</small>` : l}
                    ${i?.retailer === "rossmann" ? n`<button @click=${() => t.edit("coupon_products", { account: t.account, external: a.external })}>${t.t("coupon_products")}</button>` : l}
                    ${Array.isArray(a.products) && a.products.length ? n`<small>${a.products.join(", ")}</small>` : l}
                    ${o ? n`<small>${r.verified_zero === !0 ? t.t("eligible") : t.t("verify_free")}</small
                          ><button
                            class="primary"
                            ?disabled=${t.busy}
                            @click=${() => t.action("activate", { account: t.account, external: a.external })}
                          >
                            ${t.t(r.verified_zero === !0 ? "activate" : "activate_if_free")}
                          </button>` : n`<small>${t.t(s === "available" ? "unavailable" : s)}</small>`}
                    <button
                      class="link"
                      @click=${() => {
        t.editor = a, t.updateComplete.then(
          () => t.renderRoot.querySelector("#coupon")?.showModal()
        );
      }}
                    >
                      ${t.t("coupon_link")}
                    </button>
                  </section>`;
    })}
            </div>`
  ) : n`<p>${t.t("empty")}</p>`;
}
function de(t, e) {
  const i = (a) => t.value(a, "amount", String(e.currency ?? ""));
  return n`<div class="table responsive">
    <table>
      <thead>
        <tr>
          ${["name", "quantity", "recorded", "per_unit", "allocated", "paid", "refund"].map((a) => n`<th>${t.t(a)}</th>`)}
          <th></th>
        </tr>
      </thead>
      <tbody>
        ${m(e.items).map(
    (a) => n`<tr>
              <td>
                <button class="link" @click=${() => t.openProduct({ ...a, retailer: e.retailer })}>
                  ${a.canonical_name ?? a.name}</button
                >${a.canonical_name ? n`<small>${a.name}</small>` : l}
              </td>
              <td data-label=${t.t("quantity")}>
                ${t.value(a.quantity, "quantity")}
                ${a.unit === "piece" ? t.t("pcs") : t.t(String(a.unit ?? ""))}
              </td>
              <td data-label=${t.t("price")}>${i(a.price)}
                ${a.regular_price != null ? n`<small>${t.t("regular_price")} · ${i(a.regular_price)}</small>` : l}
                ${a.catalog ? n`<small>${t.t("catalog_price")} · ${t.date(a.catalog.stamp)}</small>${G(t, [a.catalog])}` : l}
              </td>
              <td data-label=${t.t("per_unit")}>${i(a.effective_price)}</td>
              <td data-label=${t.t("allocated")}>${i(a.allocated)}</td>
              <td data-label=${t.t("paid")}>
                <b>${i("paid" in a ? a.paid : a.net ?? a.total)}</b>
              </td>
              <td>${a.refund ? t.t("refund") : ""}</td>
              <td>
                <button class="link" @click=${() => t.assign(a)}>${t.t("mapping")}</button
                ><button
                  class="link"
                  @click=${() => {
      t.editor = a, t.effective = null;
    }}
                >
                  ${t.t("effective_rule")}
                </button>
              </td>
            </tr>`
  )}
      </tbody>
    </table>
  </div>`;
}
function Pt(t, e) {
  return n`<div class="sub">
      ${["recent_products", "frequent", "impact", "increase", "decrease"].map((i, s) => {
    const a = ["newest", "frequent", "highest", "increase", "decrease"][s];
    return n`<button
          aria-current=${t.sort === a ? "page" : "false"}
          @click=${() => t.navigate(s > 2 ? "prices" : "products", t.filters, a)}
        >
          ${t.t(i)}
        </button>`;
  })}
    </div>
    ${e.length ? n`<section>
          ${e.map(
    (i) => n`<div class="row item-row">
                ${String(i.image ?? "").startsWith("data:image/") ? n`<img width="42" height="42" alt="" src=${i.image} />` : l}<span
                  ><button class="link" @click=${() => t.openProduct(i)}>
                    ${i.canonical_name || i.name}
                  </button>
                  <small
                    >${$(i.retailer)} · ${t.date(i.last_purchase ?? i.last_observed)}
                    ${i.canonical_name ? " · " + i.name : ""}</small
                  ></span
                >
                <span>${i.visits ?? i.occurrences ?? i.observations} ×</span>
                <strong
                  >${"amount" in i ? t.value(i.amount, "amount", String(i.currency ?? "")) : t.value(i.change_percent) + "%"}</strong
                >
                <button @click=${() => t.assign(i)}>${t.t("mapping")}</button>
              </div>`
  )}
        </section>` : n`<p>${t.t("empty")}</p>`}`;
}
function ue(t, e) {
  return e.length ? n`<section class="shop">
    ${e.map((i) => {
    const s = ["pending", "accepted", "snoozed"].includes(String(i.status)), a = String(i.id), r = m(i.coupons);
    return n`<div class="row">
        ${s ? n`<input
              type="checkbox"
              aria-label=${t.t("selected") + " " + i.name}
              .checked=${t.checked.has(a)}
              @change=${(o) => {
      const c = new Set(t.checked);
      o.target.checked ? c.add(a) : c.delete(a), t.checked = c;
    }}
            />` : l}
        <span
          ><b>${i.name}</b> · ${t.value(i.quantity, "quantity")} ${t.value(i.unit, "unit")}
          <small>${t.t("predicted")} · ${t.date(i.predicted)}</small>
          ${r.length ? n`<small>${t.t("coupons")} · ${r.map((o) => o.title).join(", ")}</small>` : l}</span
        >
        <span
          >${t.t(String(i.status))}<small
            >${i.destination ? t.value(i.destination, "current_list") : l}
            ${i.write_status ? t.value(i.write_status, "write_status") : l}
            ${i.confidence ? n`${t.t("confidence")} · ${t.value(i.confidence, "confidence")}` : l}</small
          ></span
        >
        ${i.equivalent ? n`<button class="link" @click=${() => t.navigate("prices", { equivalent: i.equivalent })}>
              ${t.t("prices")}
            </button>` : l}
        <button
          @click=${() => {
      t.editor = i, t.updateComplete.then(
        () => t.renderRoot.querySelector("#suggestion")?.showModal()
      );
    }}
        >
          ${t.t(s ? "edit" : "details")}
        </button>
      </div>`;
  })}
  </section>` : n`<section>${t.t("no_suggestions")}</section>`;
}
function he(t, e) {
  return n`<div class="actions">
      <button @click=${() => t.navigate("lists")}>${t.t("advanced")}</button
      ><button class="primary" @click=${() => {
    t.edit("generate", {});
  }}>${t.t("generate")}</button>
    </div>
    ${ue(t, e)}
    ${t.checked.size ? n`<form
          @submit=${(i) => {
    const { status: s } = t.formData(i);
    t.edit("suggestions", { keys: [...t.checked], status: s });
  }}
        >
          ${t.select("status", t.choices(["accepted", "rejected", "added"]), "accepted", !1)}
          <button class="primary">${t.t("bulk_shopping")} (${t.checked.size})</button>
        </form>` : l}
    ${t.editor ? n`<dialog id="suggestion" @close=${() => t.editor = null}>
          <div class="line">
            <h3>${t.editor.name}</h3>
            <button @click=${() => t.editor = null}>${t.t("close")}</button>
          </div>
          <p>
            ${t.value(t.editor.status, "status")} · ${t.value(t.editor.quantity, "quantity")}
            ${t.value(t.editor.unit, "unit")}
          </p>
          ${t.editor?.equivalent ? n`<button @click=${() => t.navigate("prices", { equivalent: t.editor?.equivalent })}>
                ${t.t("show_prices")}
              </button>` : l}
          ${t.editor?.coupons ? n`<h3>${t.t("applicable_coupons")}</h3>
                ${t.table(t.editor.coupons, ["title", "retailer", "status", "start", "end"])}` : l}
          ${t.editor && ["pending", "accepted", "snoozed"].includes(String(t.editor.status)) ? n` <form
                @submit=${(i) => {
    const s = t.formData(i);
    t.edit("suggestions", {
      keys: [t.editor?.id],
      name: s.name,
      quantity: s.quantity.replace(",", "."),
      status: s.status,
      ...s.todo_destination ? { destination: s.todo_destination } : {},
      ...s.snooze ? { snooze: s.snooze } : {}
    });
  }}
              >
                <label
                  >${t.t("name")}<input name="name" required maxlength="191" .value=${String(t.editor.name)}
                /></label>
                <label
                  >${t.t("quantity")}<input name="quantity" required .value=${String(t.editor.quantity)}
                /></label>
                ${t.select("status", t.choices(["added", "accepted", "rejected", "snoozed"]), "added", !1)}
                ${t.select("todo_destination", t.todoChoices(), "", !0, "default")}
                <label>${t.t("snoozed")}<input name="snooze" type="date" /></label>
                <button class="primary">${t.t("save")}</button>
              </form>` : l}
        ${t.error ? n`<p class="error" role="alert">${t.t("failed")}</p>` : l}</dialog>` : l}`;
}
function pe(t, e) {
  const i = (t.directory.accounts ?? []).filter(
    (s) => s.retailer === "biedronka" && s.enabled !== !1
  );
  return n` ${i.length ? n`<details ?open=${!!t.priceBarcode}>
          <summary>${t.t("current_price")}</summary>
          <form
            @submit=${async (s) => {
    const a = await t.edit("product_search", t.formData(s), !1);
    t.priceProducts = a ?? [];
  }}
          >
            ${t.select("account", i, "", !1)}
            <label>${t.t("search")}<input name="query" maxlength="191" required /></label>
            <button>${t.t("product_search")}</button>
          </form>
          ${t.table(t.priceProducts, ["name", "ean", "retailer_code"], {
    action: "current_price",
    run: (s) => {
      s.ean && (t.priceBarcode = String(s.ean));
    }
  })}
          <form
            @submit=${async (s) => {
    t.priceResult = await t.edit("current_price", t.formData(s), !1) ?? null;
  }}
          >
            ${t.select("account", i, "", !1)}
            <label>${t.t("store_name")}<input name="store" required maxlength="24" /></label>
            <label
              >${t.t("ean")}<input
                name="ean"
                .value=${t.priceBarcode}
                required
                inputmode="numeric"
                pattern="[0-9]{8,14}"
            /></label>
            <button>${t.t("current_price")}</button>
          </form>
          ${t.priceResult ? t.table(
    [t.priceResult],
    ["store", "observed", "currency", "current", "regular", "promotional", "available"],
    { money: !0, run: () => {
    } }
  ) : l}
        </details>` : l}
    ${["increase", "decrease"].includes(t.sort) ? Pt(t, e) : l}
    <h3>${t.t("historical_prices")}</h3>
    ${t.table(
    e,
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
        t.editor = s;
      }
    }
  )}
    ${t.editor?.history ? t.table(
    t.editor.history.map((s) => ({ ...s, currency: t.editor?.currency })),
    ["date", "price"],
    { money: !0, run: () => {
    } }
  ) : l}
    <h3>${t.t("shrinkflation")}</h3>
    ${t.shrinkage.length ? t.table(
    t.shrinkage,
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
        t.editor = s;
      }
    }
  ) : n`<p>${t.t("insufficient_evidence")}</p>`}
    ${t.editor?.old_size ? n`<form
          @submit=${(s) => {
    const { confirmed: a } = t.formData(s);
    t.edit("confirm_shrinkflation", {
      key: t.editor?.id,
      confirmed: a === "on",
      filters: t.filters
    });
  }}
        >
          <label
            ><input type="checkbox" name="confirmed" .checked=${t.editor.status === "confirmed_reduction"} />
            ${t.t("confirm_replacement")}</label
          ><button>${t.t("save")}</button>
        </form>` : l}
    <h3>${t.t("price_index")}</h3>
    <p>${t.t("index_note")}</p>
    ${t.table(t.indexResult, [
    "currency",
    "reference_start",
    "reference_end",
    "index",
    "coverage_percent",
    "reference_products",
    "comparable"
  ])}`;
}
const I = ["#159b79", "#4273ae", "#df983d", "#896bb6", "#86cfb2", "#bb6170"];
function yt(t, e, i, s, a = "daily") {
  const r = e.slice().reverse().filter((h) => h[s] != null);
  if (!r.length) return t.t("empty");
  const o = r.map((h) => Number(h[s])), c = Math.max(0, ...o) || 1, d = Math.min(0, ...o), u = (h) => 100 * (h - d) / (c - d), p = (h) => t.value(h, s, i);
  return n`<section>
    <div class="line">
      <h3>${t.t(s === "receipts" ? "frequency" : "trend")}</h3>
      <small>${s === "receipts" ? t.t("receipts") : i} · ${t.t(a)}</small>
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
    const y = t.date(h.period) + " · " + p(h[s]);
    return n`<button
            aria-label=${y}
            title=${y}
            @focus=${() => t.hint = y}
            @blur=${() => t.hint = ""}
            @mouseenter=${() => t.hint = y}
            @mouseleave=${() => t.hint = ""}
            @click=${() => {
      const f = new Date(String(h.period)), v = new Date(f);
      a === "weekly" && v.setUTCDate(v.getUTCDate() + 6), t.navigate("receipts", {
        ...t.filters,
        start: String(h.period) < String(t.filters.start) ? t.filters.start : h.period,
        end: v.toISOString().slice(0, 10) > String(t.filters.end) ? t.filters.end : v.toISOString().slice(0, 10),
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
            ${g % Math.ceil(r.length / 5) === 0 ? n`<small>${t.date(h.period).slice(0, 5)}</small>` : l}
          </button>`;
  })}
      </div>
    </div>
    <small style="min-height:18px;padding-top:8px"
      >${t.hint || [t.date(r[0].period), t.date(r.at(-1)?.period)].join(" – ")}</small
    >
  </section>`;
}
function bt(t, e, i, s) {
  const a = e.filter((d) => d.amount != null).slice(0, 6), r = a.reduce((d, u) => d + Math.max(0, Number(u.amount)), 0);
  let o = 0;
  const c = (d) => s === "retailer" ? $(d.target) : t.lookup(s, d.target);
  return n`<section>
    <div class="line">
      <h3>${t.t(s === "retailer" ? "stores" : "by_category")}${e.length > 6 ? " · Top 6" : ""}</h3>
      <small>${i}</small>
    </div>
    <div class="breakdown">
      ${r && a.every((d) => Number(d.amount) >= 0) ? n`<svg viewBox="0 0 120 120" aria-hidden="true">
            ${a.map((d, u) => {
    const p = Number(d.amount) / r * 100, h = o;
    return o += p, V`<circle cx="60" cy="60" r="48" transform="rotate(-90 60 60)" fill="none" stroke=${I[u]} stroke-width="16" pathLength="100" stroke-dasharray="${p} ${100 - p}" stroke-dashoffset=${-h} />`;
  })}
          </svg>` : l}
      <div class="legend">
        ${a.length ? a.map(
    (d, u) => n`<button
                  class="row"
                  @click=${() => d.target ? t.navigate("receipts", {
      ...t.filters,
      [s]: d.target,
      ...i ? { currency: i } : {}
    }) : t.navigate("mapping", t.filters)}
                >
                  <span><i class="dot" style="background:${I[u]}"></i>${c(d)}</span
                  ><strong>${t.value(d.amount, "amount", i)}</strong>
                </button>`
  ) : t.t("empty")}
      </div>
    </div>
  </section>`;
}
function st(t, e, i = !1) {
  const s = ["date", "store_name", "account", "entries", "known_savings", "total", "receipt"];
  return e.length ? n`<div class="table responsive">
        <table>
          <thead>
            <tr>
              ${s.map((a) => n`<th>${t.t(a)}</th>`)}
            </tr>
          </thead>
          <tbody>
            ${e.map(
    (a) => n`<tr style="cursor:pointer" @click=${() => t.openReceipt(a)}>
                  ${[
      t.date(a.purchased),
      n`<b>${$(a.retailer)}</b><small>${a.store_name}</small>`,
      a.account_name,
      a.item_count ?? "—",
      t.value(a.savings, "savings", String(a.currency ?? "")),
      n`<b>${t.value(a.total, "total", String(a.currency ?? ""))}</b>${a.complete ? l : n`<small class="error">${t.t("incomplete")}</small>`}`,
      n`<button class="link">${t.t("receipt")}</button>`
    ].map(
      (r, o) => n`<td
                        data-label=${i && o !== 3 && o !== 4 && o !== 5 || o === 6 ? "" : t.t(s[o])}
                      >
                        ${r}
                      </td>`
    )}
                </tr>`
  )}
          </tbody>
        </table>
      </div>` : n`<p>${t.t("no_data")}</p>`;
}
function me(t, e) {
  const i = m(e.currency_totals), s = t.view === "analytics", a = t.extra.upcoming ?? {}, r = (o, c) => n`<div class="line">
      <h3>${t.t(o)}</h3>
      <button
        class="link"
        @click=${() => t.navigate(
    c,
    ["receipts", "products", "prices"].includes(c) ? t.filters : {},
    o === "frequent" ? "frequent" : o === "impact" ? "highest" : "newest"
  )}
      >
        ${t.t("all")} →
      </button>
    </div>`;
  return n`${t.stale() ? n`<button class="link" @click=${() => t.navigate("accounts")}>${t.t("stale")} →</button>` : l}
    ${i.length ? l : n`<section>${t.t("no_data")}</section>`}
    ${i.map((o) => {
    const c = String(o.currency ?? ""), d = (h) => m(e[h]).filter((g) => g.currency === o.currency), u = d("daily").length > 45 ? "weekly" : "daily", p = d("comparison")[0]?.change_percent;
    return n`${o.incomplete || o.known_totals !== void 0 && o.known_totals !== o.receipts ? n`<p class="error">${t.t("incomplete")} · ${c}</p>` : l}
        <div class="kpis">
          ${["actual_paid", "known_savings", "receipts", "average_basket"].map(
      (h, g) => n`<button
                class="kpi"
                @click=${() => t.navigate("receipts", { ...t.filters, ...c ? { currency: c } : {} })}
              >
                <span>${t.t(h)}</span
                ><b class="symbol">${W(["wallet", "coupons", "receipts", "shopping"][g])}</b
                ><strong>${t.value(o[h], h, c)}</strong> ${g === 0 && p != null ? n`<small
                      >${M(p) > 0 ? "+" : ""}${M(p).toLocaleString("pl-PL", {
        maximumFractionDigits: 1
      })}%
                      ${t.t("previous_window")}</small
                    >` : l}
              </button>`
    )}
        </div>
        <div class="grid">
          ${yt(t, d(u), c, "actual_paid", u)}${bt(
      t,
      d("category"),
      c,
      "category"
    )}
        </div>
        <div class="grid">
          ${s ? yt(t, d(u), c, "receipts", u) : Z(
      t,
      m(t.extra.budgets).filter((h) => h.currency === o.currency)
    )}${bt(t, d("retailer"), c, "retailer")}
        </div> `;
  })}
    ${!i.length || s ? Z(t, m(t.extra.budgets)) : m(t.extra.budgets).some((o) => !i.some((c) => c.currency === o.currency)) ? Z(
    t,
    m(t.extra.budgets).filter((o) => !i.some((c) => c.currency === o.currency))
  ) : l}
    <small>${t.t("info_lines")}</small>
    ${s ? n`<div class="grid">
            ${["frequent", "impact"].map(
    (o) => n`<section>
                  ${r(o, "products")}${m(t.extra[o]).map(
      (c) => n`<button class="row" @click=${() => t.openProduct(c)}>
                        <span>${c.canonical_name || c.name}<small>${$(c.retailer)}</small></span
                        ><strong
                          >${o === "frequent" ? c.visits ?? c.occurrences : t.value(c.amount, "amount", String(c.currency ?? ""))}</strong
                        >
                      </button>`
    )}
                </section>`
  )}
          </div>
          <section>
            ${r("price_index", "prices")}${t.table(t.indexResult, [
    "currency",
    "index",
    "coverage_percent",
    "comparable"
  ])}
            ${r("shrinkflation", "prices")}${t.shrinkage.length ? t.table(t.shrinkage, ["name", "status", "old_size", "new_size", "unit"]) : t.t("insufficient_evidence")}
          </section>` : n`<section>${r("recent", "receipts")}${st(t, m(t.extra.recent), !0)}</section>
          <div class="grid">
            ${["suggestions", "coupons"].map(
    (o) => n`<section>
                  ${r(o === "coupons" ? "expires" : "upcoming", o)}
                  ${m(a[o]).length ? m(a[o]).map(
      (c) => n`<button
                            class="row"
                            @click=${() => {
        c.account && (t.account = String(c.account)), t.navigate(o);
      }}
                          >
                            <span
                              >${c.title || c.name}<small
                                >${c.retailer ? $(c.retailer) : [c.quantity, c.unit].join(" ")}</small
                              ></span
                            >${t.date(c.end ?? c.predicted)}
                          </button>`
    ) : t.t("empty")}
                </section>`
  )}
          </div>`}`;
}
function Z(t, e) {
  return n`<section>
    <div class="line">
      <h3>${t.t("monthly_budget")}</h3>
      <button class="link" @click=${() => t.navigate("budgets")}>${t.t("budgets")} →</button>
    </div>
    ${e.length ? e.map((i) => {
    const s = (r) => t.value(r, "amount", String(i.currency)), a = M(i.utilized_percent);
    return n`<div class="line">
              <span>${i.name}</span><b>${s(i.actual)} / ${s(i.amount)}</b>
            </div>
            <progress aria-label=${i.name} value=${Math.max(0, a)} max="100"></progress>
            <div class="line">
              <small>${t.t("remaining")} · ${s(i.remaining)}</small
              ><b>${a.toLocaleString("pl-PL", { maximumFractionDigits: 1 })}%</b>
            </div>
            <small
              >${t.t("forecast")} · ${s(i.forecast)} ${i.unknown_lines ? t.t("incomplete") : ""}</small
            >`;
  }) : n`<button @click=${() => t.navigate("budgets")}>${t.t("no_budget")}</button>`}
  </section>`;
}
function ge(t, e) {
  const i = /* @__PURE__ */ new Map();
  for (const s of e) {
    const a = s.currency + " / " + String(s.unit);
    i.set(a, [...i.get(a) ?? [], s]);
  }
  return [...i].map(([s, a]) => {
    const r = a.flatMap((f) => m(f.history)), o = r.map((f) => Date.parse(String(f.date))), c = r.map((f) => M(f.price));
    if (!r.length) return l;
    const d = Math.min(...o), u = Math.max(...o), p = Math.min(...c), h = Math.max(...c), g = (f) => d === u ? 300 : 10 + 580 * (Date.parse(String(f.date)) - d) / (u - d), y = (f) => h === p ? 80 : 150 - 140 * (M(f.price) - p) / (h - p);
    return n`<section>
      <div class="line"><h3>${t.t("historical_prices")} · ${s}</h3></div>
      ${a.map(
      (f, v) => n`<span
            ><i class="dot" style="background:${I[v % 6]}"></i>${$(f.retailer)} · ${f.name}
            ${f.package_size ? [f.package_count, "×", f.package_size, f.package_unit].join(" ") : ""}
          </span>`
    )}
      <small>${t.t("price_window")}</small>
      <div class="line">
        <small>${t.t("min")} · ${t.value(p, "price", String(a[0].currency))}</small
        ><small>${t.t("max")} · ${t.value(h, "price", String(a[0].currency))}</small>
      </div>
      <svg class="pricechart" viewBox="0 0 600 160" preserveAspectRatio="none">
        ${a.map((f, v) => {
      const at = m(f.history), nt = I[v % 6];
      return V`<polyline stroke=${nt} fill="none" stroke-width="2.5" points=${at.map((_) => g(_) + "," + y(_)).join(" ")} />
 ${at.map((_) => {
        const N = $(f.retailer) + " · " + t.date(_.date) + " · " + t.value(_.price, "price", String(f.currency));
        return V`<circle tabindex="0" role="button" aria-label=${N} cx=${g(_)} cy=${y(_)} r="5" fill=${nt} @focus=${() => t.hint = N} @mouseenter=${() => t.hint = N} @click=${() => t.openReceipt(_)} @keydown=${(qt) => {
          qt.key === "Enter" && t.openReceipt(_);
        }}><title>${N}</title></circle>`;
      })}`;
    })}
      </svg>
      <div class="line">
        <small>${t.date(new Date(d).toISOString()).slice(0, 10)}</small><b>${t.hint}</b
        ><small>${t.date(new Date(u).toISOString()).slice(0, 10)}</small>
      </div>
      ${t.table(a, ["retailer", "last", "min", "max", "average", "median", "observations"], {
      money: !0,
      run: () => {
      }
    })}
    </section>`;
  });
}
function fe(t) {
  return t.detail ? n`<section>
      <button
        @click=${() => {
    t.detail = null;
  }}
      >
        ${t.t("close")}
      </button>
      <div class="line">
        <h3>${t.date(t.detail.purchased)}</h3>
        <div>
          <small>${t.t("total")}</small>
          <h2>${t.value(t.detail.total, "total", String(t.detail.currency ?? ""))}</h2>
        </div>
      </div>
      <p>
        ${[
    ...new Set(
      [t.detail.account_name, $(t.detail.retailer), t.detail.store_name].filter(Boolean)
    )
  ].join(" · ")}
      </p>
      ${t.detail.receipt_points != null ? n`<p>${t.t("receipt_points")} · ${t.detail.receipt_points}</p>` : l}
      ${t.detail.fiscal_total != null ? n`<p>${t.t("fiscal_total")} · ${t.value(t.detail.fiscal_total, "total", String(t.detail.currency))}</p>` : l}
      ${t.detail.extraction === "pdf_candidate" ? n`<small>${t.t("pdf_candidate")}</small>` : l}
      <div class="cards">${Object.entries(t.detail.coverage ?? {}).map(([e, i]) => n`<small>${t.t(e)} · ${t.t(i ? "yes" : "no")}</small>`)}</div>
      <details>
        <summary>${t.t("receipt_exclusion")}</summary>
        <form
          @submit=${(e) => {
    const { purpose: i, enabled: s } = t.formData(e);
    t.edit("rule", {
      scope: "receipt",
      target: t.detail?.id,
      purpose: i,
      enabled: s === "inherit" ? null : s === "enabled"
    });
  }}
        >
          ${t.select(
    "purpose",
    t.choices([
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
          ${t.select("enabled", t.choices(["excluded", "enabled", "inherit"]), "excluded", !1)}
          <button>${t.t("save")}</button>
        </form>
      </details>
      ${t.detail.reconciliation ? t.table(
    [{ ...t.detail.reconciliation, currency: t.detail.currency }],
    ["status", "difference", "product_expenditure", "deposits", "returns"],
    { money: !0, run: () => {
    } }
  ) : l}
      ${t.detail.complete ? l : n`<button
            @click=${async () => {
    const e = t.detail;
    await t.edit("retry_receipt", { account: e.account, external: e.external }, !1), t.error || await t.receipt(e);
  }}
          >
            ${t.t("retry")}
          </button>`}
      ${!t.detail.document_html && !t.detail.document_pdf ? n`<p>${t.t("reconstructed")}</p>` : l}
      <p>${t.t("known_savings")} · ${t.value(t.detail.savings, "amount", String(t.detail.currency ?? ""))}</p>
      ${["returning_period", "warranty_years"].map((e) => t.detail?.[e] != null ? n`<small>${t.t(e)} · ${t.detail?.[e]}</small>` : l)}
      ${de(t, t.detail)}
      ${t.editor?.id ? n`<form
            @submit=${async (e) => {
    const i = t.formData(e);
    i.effect === "inspect" ? t.effective = await t.edit("effective_rule", { item: t.editor?.id, purpose: i.purpose }, !1) ?? null : (await t.edit(
      "rule",
      {
        scope: "item",
        target: t.editor?.id,
        purpose: i.purpose,
        enabled: i.effect === "inherit" ? null : i.effect === "enabled"
      },
      !1
    ), t.effective = await t.edit("effective_rule", { item: t.editor?.id, purpose: i.purpose }, !1) ?? null);
  }}
          >
            <strong>${t.editor.name}</strong>
            ${t.select(
    "purpose",
    t.choices([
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
            ${t.select("effect", t.choices(["inspect", "enabled", "excluded", "inherit"]), "inspect", !1)}
            <button>${t.t("effective_rule")}</button>
          </form>` : l}
      ${t.effective ? t.table(
    [{ ...t.effective, target: t.lookup(String(t.effective.scope), t.effective.target) }],
    ["purpose", "included", "scope", "target"]
  ) : l}
      ${m(t.detail.adjustments).length ? t.table(
    m(t.detail.adjustments).map((e) => ({ ...e, currency: t.detail?.currency })),
    ["kind", "name", "amount"],
    { money: !0, run: () => {
    } }
  ) : l}
      ${t.detail.document_pdf ? n`<details>
            <summary>${t.t("original_pdf")}</summary>
            <form
              @submit=${async (e) => {
    const i = Number(t.formData(e).page_number), s = t.renderRoot.querySelector("#receipt-pdf"), a = String(t.detail?.document_pdf ?? "");
    if (!(!s || !a || t.busy)) {
      t.busy = !0, t.error = !1;
      try {
        const { renderPdf: r } = await import("./pdf-YbHDqCdP.js");
        t.pdfPages = await r(a, i, s), s.hidden = !1;
      } catch {
        t.error = !0;
      } finally {
        t.busy = !1;
      }
    }
  }}
            >
              <label
                >${t.t("page_number")}<input
                  name="page_number"
                  type="number"
                  value="1"
                  min="1"
                  max=${t.pdfPages || 1}
                  required
              /></label>
              <button>${t.t("render_pdf")}</button>
              ${t.pdfPages ? n`<span>${t.pdfPages}</span>` : l}
            </form>
            <canvas id="receipt-pdf" hidden style="max-width:100%;height:auto"></canvas>
            <button
              @click=${() => t.download(
    Uint8Array.from(atob(String(t.detail?.document_pdf)), (e) => e.charCodeAt(0)),
    "basketiq-receipt.pdf"
  )}
            >
              ${t.t("download_pdf")}
            </button>
          </details>` : l}
      ${t.detail.document_html ? n`<details>
            <summary>${t.t("document_layout")}</summary>
            <iframe
              title=${t.t("document_layout")}
              sandbox
              .srcdoc=${String(t.detail.document_html)}
              style="background:white;color-scheme:light;width:100%;height:24rem;border:0"
            ></iframe>
            <button
              @click=${() => {
    t.download(String(t.detail?.document_html), "basketiq-receipt.html");
  }}
            >
              ${t.t("download_safe")}
            </button>
          </details>` : l}
      ${t.detail.document_text ? n`<details>
            <summary>${t.t("document_text")}</summary>
            <pre>${t.detail.document_text}</pre>
          </details>` : l}
    </section>` : n`<details>
      <summary>${t.t("add_receipt")}</summary>
      ${t.manualForm()}${t.importForm()}${t.imageForm()}
    </details>
    ${st(t, m(t.result))}`;
}
const b = {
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
Object.assign(b, {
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
Object.assign(b, {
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
Object.assign(b, {
  pcs: ["pcs", "szt."],
  receipt_exclusion: ["Receipt rules and exclusions", "Reguły i wykluczenia paragonu"]
});
Object.assign(b, {
  no_suggestions: [
    "Generate suggestions from purchase history or add an item to My list.",
    "Utwórz propozycje na podstawie historii zakupów lub dodaj produkt w sekcji Moja lista."
  ]
});
Object.assign(b, {
  receipt_details: ["Receipt details", "Szczegóły paragonu"],
  incomplete_receipt: ["Incomplete receipt", "Niekompletny paragon"],
  pending_confirmation: ["Waiting for confirmation", "Oczekuje na potwierdzenie"]
});
Object.assign(b, { new_product: ["New canonical product", "Nowy produkt kanoniczny"], choose: ["Select", "Wybierz"], select_create: ["Create or select existing", "Utwórz lub wybierz istniejący"] });
Object.assign(b, {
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
Object.assign(b, {
  regular_price: ["Regular unit price", "Cena regularna za jednostkę"],
  validity_unknown: ["Validity unconfirmed", "Niepotwierdzony okres ważności"],
  catalog_image: ["Product image", "Zdjęcie produktu"],
  verify_free: ["Details will be checked", "Szczegóły zostaną sprawdzone"],
  activate_if_free: ["Check and activate if free", "Sprawdź i aktywuj, jeśli bezpłatny"],
  action_login: ["Sign in again when the Action session expires. Automatic renewal is unverified.", "Po wygaśnięciu sesji Action zaloguj się ponownie. Automatyczne odnawianie nie jest potwierdzone."],
  gift: ["Lidl gift", "Prezent Lidl"],
  scratch: ["Scratch card", "Zdrapka"],
  gift_status: ["Check gifts", "Sprawdź prezenty"],
  scratch_status: ["Check scratch card", "Sprawdź zdrapkę"],
  open_gift: ["Open free gift", "Otwórz bezpłatny prezent"],
  reveal_scratch: ["Reveal free scratch card", "Odkryj bezpłatną zdrapkę"],
  lottery_id: ["Lottery ID", "Identyfikator loterii"],
  reward_settings: ["Free coupons, gifts and scratch cards each have a separate switch on the account device.", "Bezpłatne kupony, prezenty i zdrapki mają osobne przełączniki w urządzeniu konta."],
  confirmed: ["Confirmed", "Potwierdzono"],
  blocked: ["Blocked", "Zablokowano"],
  point_cost: ["Requires points. Use the official app.", "Wymaga punktów. Użyj oficjalnej aplikacji."],
  unknown_cost: ["Free activation unconfirmed", "Nie potwierdzono bezpłatnej aktywacji"],
  selection_required: ["Selection required", "Wymagany wybór"],
  restricted: ["Restricted", "Ograniczenia oferty"],
  ineligible_coupon: ["Not eligible", "Niedostępna oferta"],
  points: ["Points", "Punkty"],
  action_search: ["Search Action catalog", "Szukaj w katalogu Action"],
  coupon_products: ["Related products", "Powiązane produkty"],
  week_current: ["This week", "W tym tygodniu"],
  week_upcoming: ["Next week", "W przyszłym tygodniu"],
  catalog_price: ["Current catalog", "Bieżący katalog"],
  returning_period: ["Return period", "Okres zwrotu"],
  warranty_years: ["Warranty (years)", "Gwarancja (lata)"]
});
Object.assign(b, {
  name_mappings: ["Retailer name mappings", "Mapowania nazw sieci"],
  reclassify: ["Reclassify local purchases / resume", "Klasyfikuj zakupy lokalne / wznów"],
  save_mapping: ["Save for this retailer", "Zapisz dla tej sieci"],
  delete_category: ["Delete category", "Usunąć kategorię"],
  remove_record: ["Delete", "Usuń"],
  find_category: ["Find a category", "Szukaj kategorii"],
  stat_legacy_categories: ["Retained categories", "Zachowane kategorie"],
  stat_categories: ["Imported categories", "Zaimportowane kategorie"],
  stat_mappings: ["Imported mappings", "Zaimportowane mapowania"],
  stat_preserved: ["Existing names", "Istniejące nazwy"],
  stat_previous_assignments: ["Prior assignments", "Wcześniejsze przypisania"],
  stat_same: ["Same retailer", "Ta sama sieć"],
  stat_cross: ["Other retailers", "Inne sieci"],
  stat_other: ["Other accepted", "Pozostałe zatwierdzone"],
  stat_manual: ["Preserved decisions", "Zachowane decyzje"],
  stat_conflicts: ["Conflicts", "Konflikty"],
  stat_errors: ["Errors", "Błędy"],
  stat_skipped: ["Skipped", "Pominięte"],
  stat_unrecognized: ["Unknown", "Nieznane"],
  stat_processed: ["Processed", "Przetworzone"],
  stat_suggestions: ["Suggestions", "Sugestie"],
  stat_status: ["Status", "Stan"]
});
const $e = Dt`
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
class ye extends O {
  nameOffset = 0;
  nameFilters = {};
  static properties = {
    categoryTerm: { state: !0 },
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
    super(), this.categoryTerm = "", this.view = "overview", this.inbox = {}, this.extra = {}, this.selected = null, this.notice = this.hint = this.syncing = this.scope = "", this.period = "month_now", this.result = null, this.directory = {}, this.busy = !1, this.error = !1, this.detail = null, this.editor = null, this.offset = 0, this.account = "", this.aiResult = null, this.indexResult = [], this.effective = null, this.manualLines = 1, this.notificationSettings = {}, this.aiPending = !1, this.checked = /* @__PURE__ */ new Set(), this.mappingHistory = [], this.splitRows = [], this.splitSource = "", this.splitOffset = 0, this.splitSelection = /* @__PURE__ */ new Set(), this.similarityRows = [], this.priceResult = null, this.todoDestinations = {}, this.shrinkage = [], this.aiQueue = [], this.aiCounts = {}, this.aiOffset = 0, this.pdfPages = 0, this.priceProducts = [], this.priceBarcode = "", this.splitHistory = [];
  }
  static styles = $e;
  timer;
  statusTimer;
  periodFilters = {};
  zone() {
    return this.hass.config?.time_zone;
  }
  date(e) {
    return Yt(e, this.zone());
  }
  lookup(e, i) {
    if (e === "retailer") return $(i);
    const s = { category: "categories", equivalent: "groups", group: "groups", product: "products", canonical: "products", parent: "categories", member: "members", account: "accounts" }[e];
    return this.directory[s]?.find((a) => a.id === i)?.name ?? this.t(i ? "unknown" : "unmapped");
  }
  targets(e) {
    return e === "retailer" ? this.retailers() : this.directory[e === "category" ? "categories" : e === "equivalent" ? "groups" : e + "s"] ?? [];
  }
  retailers() {
    return [...new Set((this.directory.accounts ?? []).map((e) => e.retailer))].map((e) => ({ id: e, name: $(e) }));
  }
  stale() {
    return this.directory.accounts?.some((e) => e.retailer !== "manual" && (!e.enabled || e.sync?.status !== "success"));
  }
  dates(e) {
    const i = $t(this.zone()), s = new Date(i);
    return e === "month_now" ? s.setUTCDate(1) : s.setUTCDate(s.getUTCDate() - Number(e.slice(4)) + 1), { start: s.toISOString().slice(0, 10), end: i };
  }
  setPeriod(e, i) {
    if (e === "period" ? (this.period = i, i !== "custom" && Object.assign(this.periodFilters, this.dates(i))) : i ? this.periodFilters[e] = i : delete this.periodFilters[e], e === "retailer" && delete this.periodFilters.account, String(this.periodFilters.start) > String(this.periodFilters.end)) {
      this.error = !0;
      return;
    }
    this.filters = { ...this.periodFilters }, this.load();
  }
  toolbar() {
    const e = this.periodFilters;
    return n`<div class="tools">${["period", "retailer", "account"].map((i) => {
      const s = i === "period" ? this.choices(["month_now", "last30", "last90", "last365", "custom"]) : i === "retailer" ? this.retailers() : (this.directory.accounts ?? []).filter((r) => !e.retailer || r.retailer === e.retailer), a = i === "period" ? this.period : e[i] ?? "";
      return n`<select aria-label=${this.t(i === "period" ? "date" : i)} @change=${(r) => this.setPeriod(i, r.target.value)}>
      ${i !== "period" ? n`<option value="" ?selected=${!a}>${this.t(i === "account" ? "all_accounts" : "all_stores")}</option>` : l}
      ${s.map((r) => n`<option value=${r.id} ?selected=${a === r.id}>${r.name}</option>`)}</select>`;
    })}
      ${this.period === "custom" ? ["start", "end"].map((i) => n`<label>${this.t(i)}<input type="date" .value=${String(e[i])} @change=${(s) => this.setPeriod(i, s.target.value)}></label>`) : l}</div>`;
  }
  quick() {
    return n`<form class="quick" @submit=${(e) => {
      const i = this.formData(e).term.trim();
      clearTimeout(this.timer), this.navigate("products", i ? { search: i } : {});
    }}>
      ${W("search")}<input type="search" name="term" autocomplete="off" placeholder=${this.t("search")} aria-label=${this.t("search")} maxlength="191" .value=${String(this.filters.search ?? "")} @input=${(e) => {
      if (this.view !== "products") return;
      const i = e.target.value.trim();
      clearTimeout(this.timer), this.timer = window.setTimeout(() => {
        this.filters = { ...this.filters }, i ? this.filters.search = i : delete this.filters.search, this.offset = 0, this.load();
      }, 320);
    }}><button aria-label=${this.t("search")}>→</button></form>`;
  }
  friendly(e) {
    return this.hass.states[e]?.attributes?.friendly_name ?? e;
  }
  async changeItem(e, i) {
    const s = this.result?.entity;
    if (!(!e || !s || this.busy)) {
      this.busy = !0, this.notice = "";
      try {
        await this.hass.callService("todo", i ? "update_item" : "add_item", { entity_id: s, item: e, ...i ? { status: i } : {} }), this.notice = this.t("saved"), await this.load();
      } catch {
        this.error = !0;
      } finally {
        this.busy = !1;
      }
    }
  }
  owned(e) {
    const i = m(e?.items);
    return n`<form @submit=${async (s) => {
      const a = s.currentTarget, r = this.formData(s).item.trim();
      await this.changeItem(r), this.error || a.reset();
    }}>
      <label>${this.t("name")}<input name="item" required maxlength="191"></label>
      <button class="primary" ?disabled=${!e?.entity || this.busy}>${this.t("add_item")}</button></form>
      <section>${i.length ? i.map((s) => n`<div class="row"><span>${s.name}<small>${this.t(String(s.status))} · ${s.description ?? ""}</small></span>
        <button ?disabled=${this.busy} @click=${() => this.changeItem(String(s.id), s.status === "completed" ? "needs_action" : "completed")}>${this.t(s.status === "completed" ? "restore_item" : "complete_item")}</button></div>`) : this.t("empty")}</section>`;
  }
  async syncAccount(e) {
    this.syncing = e, this.notice = "", this.error = !1;
    try {
      await this.hass.callService("basketiq", "refresh", { account: e }), this.notice = this.t("success");
    } catch {
      this.notice = this.t("sync_failure");
    } finally {
      this.syncing = "", await this.load(!0);
    }
  }
  openReceipt(e) {
    this.view !== "receipts" && this.navigate("receipts", this.filters), this.receipt(e);
  }
  openProduct(e) {
    if (!e.canonical && !e.product && !e.name) {
      this.assign(e);
      return;
    }
    const i = e.canonical ? { product: e.canonical } : typeof e.product == "string" ? { retailer_product: e.product } : { label: e.name, retailer: e.retailer };
    this.navigate("product_detail", i), this.splitSource = String(e.canonical ?? ""), this.splitRows = [], this.splitSelection = /* @__PURE__ */ new Set(), this.selected = { ...e, sample_item: e.sample_item ?? e.id };
  }
  assign(e) {
    this.editor = { ...e, product: typeof e.product == "string" ? e.product : null, kind: "assignment", sample_item: e.sample_item ?? e.id }, this.aiResult = null, this.similarityRows = [];
    const i = this.editor;
    this.hass.callWS({ type: "basketiq/edit", operation: "review", data: { item: i.sample_item } }).then((s) => {
      this.editor === i && s?.retailer && (this.editor = { ...i, ...s, label: s.name });
    }).catch(() => {
    }), this.updateComplete.then(() => this.renderRoot.querySelector("#assign")?.showModal());
  }
  async load(e = !1) {
    const i = ++this.request;
    this.busy = !0, this.error = !1;
    const s = this.view, a = (r, o = {}) => this.hass.callWS({ type: "basketiq/query", view: r, ...o });
    try {
      if (e || !this.directory.accounts || ["accounts", "diagnostics"].includes(s)) {
        const p = await a("directory");
        if (i !== this.request) return;
        if (!this.hass.language?.startsWith("pl"))
          for (const h of p.categories ?? []) h.english && (h.name = h.english);
        if (this.directory = p, clearTimeout(this.statusTimer), ["accounts", "diagnostics"].includes(s)) {
          const h = p.accounts.map((g) => g.busy ? 5e3 : Date.parse(String(g.sync?.retry_deadline)) - Date.now()).filter((g) => g > 0);
          h.length && (this.statusTimer = window.setTimeout(() => {
            this.view === s && !this.syncing && this.load(!0);
          }, Math.min(...h, 2147483e3) + 100));
        }
        p.accounts.some((h) => h.id === this.account) || (this.account = String(p.accounts.find((h) => h.retailer !== "manual")?.id ?? ""));
      }
      const r = { analytics: "overview", settings: "rules", product_detail: "prices", notifications: "notification_settings", lists: "todo_destinations", intelligence: "mapping" }[s] ?? s, o = { filters: this.filters, sort: this.sort, offset: this.offset, ...s === "budgets" && this.month ? { month: this.month } : {} }, c = {};
      ["categories", "diagnostics", "database", "accounts"].includes(r) || (["coupons", "loyalty"].includes(r) ? this.account && (c.main = a(r, { ...o, account: this.account })) : s !== "product_detail" && (c.main = a(r, o))), r === "overview" && (c.budgets = a("budgets", { month: String(this.filters.end ?? $t(this.zone())).slice(0, 7) }), s === "overview" ? (c.recent = a("receipts", { filters: this.filters, limit: 5 }), c.upcoming = a("upcoming", { filters: this.filters })) : (c.frequent = a("products", { filters: this.filters, sort: "frequent", limit: 5 }), c.impact = a("products", { filters: this.filters, sort: "highest", limit: 5 }))), s === "product_detail" && (c.purchases = a("receipts", o), c.main = a("prices", { ...o, offset: 0, limit: 100 })), ["prices", "analytics"].includes(s) && (c.index = a("price_index", { filters: this.filters }), c.shrinkage = a("shrinkflation", { filters: this.filters, offset: this.offset })), r === "suggestions" && (c.destinations = a("todo_destinations")), ["products", "mapping", "intelligence", "product_detail"].includes(s) && (c.splits = a("split_history")), r === "mapping" && (s === "mapping" && (c.names = a("name_mappings", { filters: this.nameFilters, offset: this.nameOffset })), c.history = a("mapping_history"), Object.keys(this.hass.states).some((p) => p.startsWith("ai_task.")) && (c.queue = this.loadQueue(this.aiOffset, i)));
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
  navigate(e, i = {}, s = "newest") {
    clearTimeout(this.timer), clearTimeout(this.statusTimer), this.view = e, this.hint = this.notice = this.scope = "", this.detail = this.selected = this.editor = this.aiResult = this.effective = this.priceResult = null, this.priceProducts = [], this.offset = 0, this.sort = s, this.extra = {}, this.filters = ["overview", "analytics"].includes(e) ? { ...this.periodFilters } : i, this.checked = /* @__PURE__ */ new Set(), this.result = null, this.load();
  }
  t(e) {
    return b[e]?.[this.hass?.language?.startsWith("pl") ? 1 : 0] ?? e.replaceAll("_", " ");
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
  async loadSplit(e, i = 0) {
    this.error = !1;
    try {
      this.splitRows = await this.hass.callWS({ type: "basketiq/query", view: "split_items", filters: { product: e }, offset: i }), e !== this.splitSource && (this.splitSelection = /* @__PURE__ */ new Set()), this.splitSource = e, this.splitOffset = i;
    } catch {
      this.error = !0;
    }
  }
  splitForm() {
    return n`<details><summary>${this.t("split_product")}</summary>
      <form @submit=${(e) => {
      this.loadSplit(this.formData(e).source);
    }}>
        ${this.select("source", this.directory.products ?? [], this.splitSource, !1)}
        <button>${this.t("split_items")}</button>
      </form>
      ${this.splitRows.length ? n`<ul>${this.splitRows.map((e) => n`<li><label>
        <input type="checkbox" .checked=${this.splitSelection.has(String(e.id))} @change=${(i) => {
      const s = new Set(this.splitSelection);
      i.target.checked ? s.add(String(e.id)) : s.delete(String(e.id)), this.splitSelection = s;
    }}>${[e.purchased, e.account_name, e.name, e.quantity, e.unit, this.value(e.total, "total", String(e.currency ?? ""))].join(" · ")}
      </label></li>`)}</ul>` : l}
      ${this.splitOffset ? n`<button @click=${() => {
      this.loadSplit(this.splitSource, this.splitOffset - 25);
    }}>${this.t("previous")}</button>` : l}
      ${this.splitRows.length === 25 ? n`<button @click=${() => {
      this.loadSplit(this.splitSource, this.splitOffset + 25);
    }}>${this.t("next")}</button>` : l}
      ${this.splitSelection.size ? n`<form @submit=${async (e) => {
      const { destination: i, name: s, future: a } = this.formData(e);
      await this.edit("split", {
        source: this.splitSource,
        items: [...this.splitSelection],
        ...s ? { name: s } : { destination: i },
        future: a === "on"
      }, !1) && (this.splitSelection = /* @__PURE__ */ new Set(), await this.loadSplit(this.splitSource), await this.load());
    }}>
        ${this.select("destination", (this.directory.products ?? []).filter((e) => e.id !== this.splitSource))}
        <label>${this.t("name")}<input name="name" maxlength="191"></label>
        <label><input name="future" type="checkbox">${this.t("future_matches")}</label>
        <button>${this.t("split_product")} (${this.splitSelection.size})</button>
      </form>` : l}
      ${this.splitHistory.length ? n`<h3>${this.t("split_history")}</h3>
        ${this.table(this.splitHistory.map((e) => {
      const i = (a) => this.directory.products?.find((r) => r.id === a)?.name ?? a, s = Object.entries(e.impact ?? {}).map(([a, r]) => {
        const { amount: o, unknown: c } = r;
        return [this.value(o, "total", a), c ? `${c} · ${this.t("unknown")}` : ""].filter(Boolean).join(" + ");
      }).join("; ");
      return { ...e, source: i(e.source), destination: i(e.destination), lines_moved: e.lines, mapped_expenditure: s };
    }), ["stamp", "source", "destination", "lines_moved", "mapped_expenditure", "undone"], {
      action: "undo_split",
      run: async (e) => {
        e.undone || (await this.edit("undo_split", { operation: e.operation }, !1), this.error || (this.splitSource && await this.loadSplit(this.splitSource), await this.load()));
      }
    })}` : l}
    </details>`;
  }
  todoChoices() {
    return [{ id: "owned", name: this.t("owned") }, ...(this.todoDestinations.entities ?? []).filter((e) => e.supported)];
  }
  todoForm() {
    const e = this.todoDestinations.settings ?? {};
    return n`<details><summary>${this.t("todo_destination")}</summary><p>${this.t("todo_provider_limit")}</p>
      ${(this.todoDestinations.entities ?? []).filter((i) => !i.supported).map((i) => n`<p>${i.name} · ${this.t("unsupported")}</p>`)}
      ${["default", "product", "category"].map((i) => n`<form @submit=${(s) => {
      this.edit("todo_destination", { scope: i, ...this.formData(s) });
    }}>
        ${i === "default" ? n`<strong>${this.t(i)}</strong>` : this.select("target", i === "product" ? this.directory.products ?? [] : this.directory.categories ?? [], "", !1)}
        ${this.select("entity", this.todoChoices(), i === "default" ? String(e.default ?? "owned") : "", i !== "default")}
        <button>${this.t("save")}</button>
      </form>`)}
      ${["product", "category"].map((i) => Object.entries(e[i] ?? {}).map(([s, a]) => n`<p>${(i === "product" ? this.directory.products : this.directory.categories)?.find((r) => r.id === s)?.name ?? this.t("unknown")} · ${this.todoChoices().find((r) => r.id === a)?.name ?? this.t("unknown")}</p>`))}
    </details>`;
  }
  async edit(e, i, s = !0) {
    if (!this.busy) {
      this.notice = "", this.aiPending = ["classify", "receipt_image", "explain"].includes(e), this.busy = !0, this.error = !1;
      try {
        const a = await this.hass.callWS({ type: "basketiq/edit", operation: e, data: i });
        return s && (["assign", "name_mapping"].includes(e) && this.detail && await this.receipt(this.detail), this.editor = null, this.checked = /* @__PURE__ */ new Set(), this.notice = this.t("saved"), await this.load(!0)), a;
      } catch {
        this.error = !0;
      } finally {
        this.aiPending = !1, this.busy = !1;
      }
    }
  }
  async action(e, i = {}) {
    if (this.error = !1, !this.busy) {
      this.busy = !0, this.notice = "";
      try {
        await this.hass.callService("basketiq", e, i), this.notice = this.t("success"), await this.load(!0);
      } catch {
        this.error = !0, this.busy = !1;
      }
    }
  }
  value(e, i = "", s) {
    if (e == null || e === "") return "—";
    if (i === "retailer") return $(e);
    if (i === "unit" && e === "piece") return this.t("pcs");
    if (["category", "parent", "equivalent", "member"].includes(i) && this.targets(i === "parent" ? "category" : i).some((a) => a.id === e)) return String(this.lookup(i, e));
    if (["before", "after", "purchased", "last_purchase", "last_observed", "stamp", "start", "end", "observed", "date", "predicted", "next_purchase", "reference_start", "reference_end", "period"].includes(i)) return this.date(e);
    if (["unit", "destination", "current_list", "write_status"].includes(i)) return String(this.todoChoices().find((a) => a.id === e)?.name ?? this.t(String(e)));
    if (typeof e == "string" && ["quantity", "suggested_quantity", "last_quantity", "old_size", "new_size"].includes(i)) return String(e).replace(".", ",");
    if (typeof e == "boolean") return this.t(e ? "yes" : "no");
    if (typeof e == "object" && "numerator" in e) {
      const a = e;
      return this.value(a.numerator / a.denominator, i, s);
    }
    if (typeof e == "number") {
      if (s === "" && ["amount", "actual_paid", "average_basket", "total", "savings", "known_savings", "price", "last", "min", "max", "median", "average"].includes(i)) return "—";
      if (["old_size", "new_size"].includes(i)) return e.toLocaleString("pl-PL", { maximumFractionDigits: 5 });
      const a = s && !["receipts", "known_totals", "incomplete", "unknown_lines", "utilized_percent", "lines", "observations", "reconciled", "unreconciled", "change_percent"].includes(i);
      return new Intl.NumberFormat("pl-PL", a ? { style: "currency", currency: s, maximumFractionDigits: 2 } : { maximumFractionDigits: 2 }).format(a ? e / 100 : e);
    }
    return ["status", "scope", "kind", "purpose"].includes(i) ? this.t(String(e)) : String(e);
  }
  table(e, i, s) {
    return e.length ? n`<div class="table responsive"><table><thead><tr>
      ${s?.select ? n`<th scope="col">${this.t("selected")}</th>` : l}
      ${i.map((a) => n`<th scope="col">${this.t(a)}</th>`)}
      ${s?.action ? n`<th scope="col">${this.t(s.action)}</th>` : l}
      </tr></thead><tbody>${e.map((a) => n`<tr>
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
  select(e, i, s = "", a = !0, r = "any") {
    return n`<label>${this.t(e.replace(/\d+$/, ""))}<select @change=${(o) => {
      e === "scope" && (this.scope = o.target.value);
    }} name=${e} .value=${s} ?required=${!a}>
      ${a ? n`<option value="">${this.t(r)}</option>` : l}
      ${i.map((o) => n`<option .value=${String(o.id)} ?selected=${s === o.id}>${o.name}</option>`)}
    </select></label>`;
  }
  choices(e) {
    return e.map((i) => ({ id: i, name: this.t(i) }));
  }
  formData(e) {
    return e.preventDefault(), Object.fromEntries(new FormData(e.currentTarget));
  }
  filtersForm() {
    const e = this.directory, i = String(this.filters.search ?? "");
    return n`<form @submit=${(s) => {
      const { sort: a, ...r } = this.formData(s);
      this.sort = a || "newest", this.filters = Object.fromEntries(Object.entries(r).filter(([, o]) => o !== "").map(([o, c]) => [o, ["minimum", "maximum"].includes(o) ? T(c) : c])), this.offset = 0, this.editor = null, this.checked = /* @__PURE__ */ new Set(), this.load();
    }}>
      <label>${this.t("search")}<input name="search" .value=${i} maxlength="191"></label>
      ${["start", "end"].map((s) => n`<label>${this.t(s)}<input name=${s} type="date" .value=${String(this.filters[s] ?? "")}></label>`)}
      ${this.select("account", e.accounts ?? [], String(this.filters.account ?? ""))}
      ${this.select("retailer", [...new Set((e.accounts ?? []).map((s) => s.retailer))].map((s) => ({ id: s, name: $(s) })), String(this.filters.retailer ?? ""))}
      <label>${this.t("currency")}<input name="currency" maxlength="3" pattern="[A-Z]{3}" .value=${String(this.filters.currency ?? "")}></label>
      ${this.select("member", e.members ?? [], String(this.filters.member ?? ""))}
      ${this.select("category", e.categories ?? [], String(this.filters.category ?? ""))}
      ${this.select("product", e.products ?? [], String(this.filters.product ?? ""))}
      ${this.select("equivalent", e.groups ?? [], String(this.filters.equivalent ?? ""))}
      ${this.view === "receipts" ? n`${["minimum", "maximum"].map((s) => n`<label>${this.t(s)}
        <input type="number" step="0.01" name=${s} .value=${this.filters[s] != null ? (Number(this.filters[s]) / 100).toFixed(2) : ""}></label>`)}
        ${this.select("sort", this.choices(["newest", "oldest", "highest"]), this.sort, !1)}` : l}
      <button class="primary">${this.t("search")}</button>
    </form>`;
  }
  download(e, i) {
    const s = URL.createObjectURL(new Blob([e], { type: "application/octet-stream" })), a = document.createElement("a");
    a.href = s, a.download = i, a.click(), setTimeout(() => URL.revokeObjectURL(s), 1e3);
  }
  receiptRequest = 0;
  async receipt(e) {
    this.error = !1, this.pdfPages = 0;
    const i = this.request, s = ++this.receiptRequest;
    try {
      const a = await this.hass.callWS({ type: "basketiq/query", view: "receipt", account: e.account, external: e.external });
      i === this.request && s === this.receiptRequest && (this.detail = a, this.editor = null, this.effective = null);
    } catch {
      this.error = !0;
    }
  }
  catalogEditor(e) {
    const i = this.editor?.kind === e ? this.editor : null;
    return n`<form @submit=${(s) => {
      const a = this.formData(s);
      this.edit("catalog", {
        kind: e,
        name: a.name,
        ...i ? { key: i.id } : {},
        ...e === "category" ? { parent: a.parent || null, archived: !!a.archived } : {},
        ...e === "product" ? { category: a.category || null, equivalent: a.equivalent || null } : {}
      });
    }}>
      <label>${this.t(e)}<input name="name" required maxlength="191" .value=${String(i?.name ?? "")}></label>
      ${e === "category" ? n`${this.select("parent", this.directory.categories ?? [], String(i?.parent ?? ""))}
        <label>${this.t("archived")}<input name="archived" type="checkbox" .checked=${!!i?.archived}></label>` : l}
      ${e === "product" ? n`${this.select("category", this.directory.categories ?? [], String(i?.category ?? ""))}
        ${this.select("equivalent", this.directory.groups ?? [], String(i?.equivalent ?? ""))}` : l}
      <button class="primary">${this.t(i ? "save" : "create")}</button>
      ${i ? n`<button type="button" @click=${() => {
      this.editor = null;
    }}>${this.t("close")}</button>` : l}
    </form>`;
  }
  async loadQueue(e, i = this.request) {
    try {
      const s = await this.hass.callWS({ type: "basketiq/query", view: "ai_queue", offset: e });
      i === this.request && (this.aiQueue = s.rows, this.aiCounts = s.counts, this.aiOffset = e);
    } catch {
      i === this.request && (this.error = !0);
    }
  }
  queueForm() {
    const e = Object.keys(this.hass.states).filter((i) => i.startsWith("ai_task."));
    return !e.length || this.view !== "mapping" ? l : n`<details><summary>${this.t("ai_queue")}</summary><p>${this.t("ai_notice")}</p>
      ${this.checked.size ? n`<form @submit=${(i) => {
      const s = this.formData(i);
      this.edit("queue_ai", { entity: s.ai, items: [...this.checked], batch_size: Number(s.batch_size) });
    }}>
        ${this.select("ai", e.map((i) => ({ id: i, name: this.friendly(i) })), "", !1)}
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
  mapping(e, i = !1) {
    return n`
      ${this.view === "mapping" ? se(this) : l}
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
      ${this.table(e, ["name", "retailer", "occurrences", "canonical_name"], { action: "edit", select: (s) => String(s.sample_item), run: (s) => {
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
        <form @submit=${(e) => {
      const i = this.formData(e), a = this.editor[{ item: "sample_item", retailer_product: "product", gtin: "gtin" }[i.scope] ?? ""];
      this.edit("assign", { assignments: [{ scope: i.scope, target: a, canonical: i.product || null }] });
    }}>
          <strong>${this.editor.name}</strong>
          ${this.select("scope", this.choices(["item", ...this.editor.product ? ["retailer_product"] : [], ...this.editor.gtin ? ["gtin"] : []]), "item", !1)}
          ${this.select(
      "product",
      this.directory.products ?? [],
      String(this.editor.canonical ?? this.directory.products?.find((e) => String(e.name).toLowerCase().trim() === String(this.editor?.name).toLowerCase().trim())?.id ?? ""),
      !0,
      "no_mapping"
    )}
          <button class="primary">${this.t("assignments")}</button>
        </form>
        ${this.error ? n`<p class="error" role="alert">${this.t("failed")}</p>` : l}
        ${this.editor.label && this.editor.retailer ? Q(this, this.editor) : l}
        <details><summary>${this.t("new_product")}</summary><form @submit=${async (e) => {
      const { name: i, category: s, equivalent: a } = this.formData(e), r = i.trim();
      if (!r) return;
      const o = this.directory.products?.find((d) => String(d.name).toLocaleLowerCase("pl") === r.toLocaleLowerCase("pl")), c = o?.id ?? await this.edit("catalog", { kind: "product", name: r, category: s || null, equivalent: a || null }, !1);
      typeof c == "string" && this.editor && (o || (this.directory = { ...this.directory, products: [...this.directory.products ?? [], { id: c, name: r, category: s, equivalent: a }] }), this.editor = { ...this.editor, canonical: c });
    }}>
        <label>${this.t("name")}<input name="name" required maxlength="191" .value=${String(this.aiResult?.normalized_name ?? "")}></label>
        ${this.select("category", this.directory.categories ?? [], String(this.directory.categories?.find((e) => e.name === this.aiResult?.category)?.id ?? ""), !0, "unmapped")}
        ${this.select("equivalent", this.directory.groups ?? [], String(this.directory.groups?.find((e) => e.name === this.aiResult?.group)?.id ?? ""), !0, "unmapped")}
        <button>${this.t("select_create")}</button></form></details>
        <button @click=${async () => {
      const e = await this.edit("similarity", { item: this.editor?.sample_item }, !1);
      this.similarityRows = e ?? [];
    }}>${this.t("similarity")}</button>
        ${this.table(
      this.similarityRows.map((e) => ({ ...e, reasons: String(e.reasons).split(", ").map((i) => this.t(i)).join(", ") })),
      ["name", "score", "reasons"],
      { action: "choose", run: (e) => {
        this.editor = { ...this.editor, canonical: e.id };
      } }
    )}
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
        </details>` : l}
        ${Object.keys(this.hass.states).some((e) => e.startsWith("ai_task.")) ? n`
          <details><summary>${this.t("ai_classify")}</summary><p>${this.t("ai_notice")}</p>
          <form @submit=${async (e) => {
      const i = this.formData(e);
      this.aiResult = await this.edit("classify", { entity: i.ai, item: this.editor?.sample_item }, !1) ?? null;
    }}>
            ${this.select("ai", Object.keys(this.hass.states).filter((e) => e.startsWith("ai_task.")).map((e) => ({ id: e, name: this.friendly(e) })), "", !1)}
            <button>${this.t("ai_classify")}</button>
          </form>
          ${this.aiResult ? this.table([this.aiResult], ["normalized_name", "category", "group", "model_confidence", "explanation"]) : l}
          </details>` : l}</dialog>` : l;
  }
  budget(e) {
    return n`<form @submit=${(i) => {
      const { month: s } = this.formData(i);
      this.month = s, this.load();
    }}><label>${this.t("date")}<input type="month" name="month" .value=${this.month}></label><button>${this.t("refresh")}</button></form>
    ${this.table(
      e,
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
    const e = Object.keys(this.hass.states).filter((i) => i.startsWith("ai_task."));
    return e.length ? n`<details><summary>${this.t("receipt_image")}</summary><p>${this.t("image_notice")}</p>
      <form @submit=${async (i) => {
      const { ai: s, source: a } = this.formData(i);
      this.aiResult = await this.edit("receipt_image", { entity: s, source: a }, !1) ?? null;
    }}>
        ${this.select("ai", e.map((i) => ({ id: i, name: this.friendly(i) })), "", !1)}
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
    return n`<details><summary>${this.t("manual_receipt")}</summary><form @submit=${(e) => {
      const i = this.formData(e), s = Array.from({ length: this.manualLines }, (a, r) => ({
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
      ${Array.from({ length: this.manualLines }, (e, i) => n`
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
      <form @submit=${(e) => {
      this.edit("import", this.formData(e));
    }}>
        ${this.select("format", this.choices(["json", "csv"]), "json", !1)}
        <label>${this.t("source")}<textarea name="source" rows="5" maxlength="500000" required></textarea></label>
        <button class="primary">${this.t("import")}</button>
      </form>
    </details>`;
  }
  automationForm() {
    return n`<details><summary>${this.t("todo_complete")}</summary>
      <form @submit=${(e) => {
      const { equivalent: i, enabled: s } = this.formData(e);
      this.edit("rule", { scope: "equivalent", target: i, purpose: "todo_complete", enabled: s === "enabled" });
    }}>
        ${this.select("equivalent", this.directory.groups ?? [], "", !1)}
        ${this.select("enabled", this.choices(["enabled", "excluded"]), "excluded", !1)}
        <button>${this.t("save")}</button>
      </form>
    </details><details><summary>${this.t("automation")}</summary>
      <form @submit=${(e) => {
      const i = this.formData(e);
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
    const e = Object.keys(this.hass.states).filter((c) => c.startsWith("notify.")), i = [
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
        entities: e.filter((u) => d[u] === "on"),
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
        <fieldset><legend>${this.t("recipients")}</legend>${e.map((c) => n`<label>${this.friendly(c)}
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
      <form @submit=${(e) => {
      const { account: i, enabled: s } = this.formData(e);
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
      ${Object.entries({ product: "products", group: "groups", category: "categories" }).map(([e, i]) => n`
        <form @submit=${(s) => {
      const a = this.formData(s);
      this.edit("rule", { scope: e, target: a[e], purpose: "coupon_auto", enabled: a.enabled === "enabled" });
    }}>
          ${this.select(e, this.directory[i] ?? [], "", !1)}
          ${this.select("enabled", this.choices(["enabled", "excluded"]), "enabled", !1)}
          <button>${this.t("save")}</button>
        </form>`)}
    </details>`;
  }
  aiAnalysis() {
    const e = Object.keys(this.hass.states).filter((i) => i.startsWith("ai_task."));
    return e.length ? n`<details><summary>${this.t("ai_analysis")}</summary><p>${this.t("ai_analysis_notice")}</p>
      <form @submit=${async (i) => {
      const { ai: s, period: a } = this.formData(i);
      this.aiResult = await this.edit("explain", { entity: s, period: a }, !1) ?? null;
    }}>
        ${this.select("ai", e.map((i) => ({ id: i, name: this.friendly(i) })), "", !1)}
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
    const e = Array.isArray(this.result) ? this.result : [], i = this.result;
    switch (this.view) {
      case "overview":
      case "analytics":
        return n`${me(this, i ?? {})}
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
        return fe(this);
      case "products":
        return n`${Pt(this, e)}${this.splitForm()}<details><summary>${this.t("mappings")}</summary>${this.mapping(e, !0)}</details>`;
      case "product_detail":
        return n`<section><h3>${this.selected?.canonical_name || this.selected?.name}</h3><small>${this.selected?.name}</small>
        <div class="actions"><button @click=${() => this.assign(this.selected)}>${this.t("mapping")}</button>
        ${this.selected?.canonical ? n`<button @click=${() => {
          this.scope = "product", this.view = "settings", this.editor = { target: this.selected?.canonical }, this.load();
        }}>${this.t("rules")}</button>` : l}
        ${this.directory.accounts?.some((s) => s.retailer === "biedronka" && s.enabled) ? n`<button @click=${() => {
          this.priceBarcode = String(this.selected?.gtin ?? ""), this.navigate("prices", this.filters);
        }}>${this.t("current_price")}</button>` : l}</div></section>
        ${ge(this, e)}${e.length ? l : n`<p>${this.t("insufficient_evidence")}</p>`}
        ${this.splitForm()}<h3>${this.t("receipts")}</h3>${st(this, m(this.extra.purchases))}`;
      case "mapping":
        return this.mapping(e);
      case "categories":
        return n`
        <details><summary>${this.t("merge_category")}</summary>
          <form @submit=${(s) => {
          const a = this.formData(s);
          confirm(this.t("merge_category") + "?") && this.edit("merge_category", a);
        }}>
            ${this.select("source", this.directory.categories ?? [], "", !1)}
            ${this.select("destination", this.directory.categories ?? [], "", !1)}
            <button>${this.t("merge_category")}</button>
          </form>
        </details>
        ${this.catalogEditor("category")}
        ${ee(this)}
        ${this.catalogEditor("group")}
        ${this.table(this.directory.groups ?? [], ["name"], { action: "edit", run: (s) => {
          this.editor = { ...s, kind: "group" };
        } })}`;
      case "coupons":
        return n`${le(this, e)}${this.couponFilter()}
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
        return pe(this, e);
      case "budgets":
        return this.budget(e);
      case "predictions":
        return n`<p>${this.t("model")}</p>
        ${this.table(
          e,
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
        return he(this, e);
      case "accounts":
      case "diagnostics":
        return ce(this);
      case "database":
        return n`<section><button @click=${() => {
          this.action("export");
        }}>${this.t("export")}</button><p><a style="color:var(--link)" href="/config/integrations/integration/basketiq">${this.t("settings_ha")} →</a></p></section>`;
      case "notifications":
        return this.notificationForm();
      case "lists":
        return n`${this.todoForm()}${this.automationForm()}`;
      case "intelligence":
        return Object.keys(this.hass.states).some((s) => s.startsWith("ai_task.")) ? n`${this.aiAnalysis()}${this.imageForm()}${this.mapping(e)}` : n`<p>${this.t("no_ai")}</p>`;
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
        ${this.table(e.map((s) => ({ ...s, target: this.lookup(String(s.scope), s.target) })), ["scope", "target", "purpose", "included"])}`;
    }
  }
  render() {
    const e = ["receipts", "products", "product_detail", "mapping", "coupons", "prices", "predictions", "suggestions", "settings", "intelligence", "shopping_items"].includes(this.view) && !this.detail, i = it(this.view);
    return n`<header><div><ha-menu-button .hass=${this.hass} .narrow=${this.narrow}></ha-menu-button><img src="/basketiq_static/icon.png" alt=""><h1>BasketIQ</h1>
      <nav aria-label="BasketIQ">${ae.map((s) => At(this, s, !0))}</nav>
      <button title=${this.t("reload")} aria-label=${this.t("reload")} @click=${() => {
      this.load(!0);
    }} ?disabled=${this.busy}>${W("reload")}</button></div></header>
      <main aria-busy=${this.busy}>
        <div class="title"><h2>${this.t(i)}</h2>${["overview", "analytics"].includes(this.view) ? this.toolbar() : l}
        ${["overview", "products"].includes(this.view) ? this.quick() : l}</div>
        ${re(this)}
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
        ${e && (this.offset > 0 || m(this.result).length >= 25 || m(this.extra.purchases).length >= 25 || m(this.result?.items).length >= 25) ? n`<div class="actions">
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
customElements.define("basketiq-panel", ye);
export {
  ye as BasketPanel
};
