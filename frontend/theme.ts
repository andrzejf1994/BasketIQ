import { css } from "lit";
export const theme = css`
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
