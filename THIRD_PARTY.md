# Credits and licences

Lyra Qt adapts the design of shadcn/ui for native PySide6 applications. Sangeethsivan Sivakumar and contributors maintain the Python implementation independently. Its original code is available under MIT. [Project repository](https://github.com/SangeethsivanSivakumar/lyra-qt)

## shadcn/ui

Copyright 2023 shadcn. MIT covers the upstream project. Lyra Qt adapts component design, block and chart fixtures, Typeset samples and the cover illustration. The SQLite catalogue records the upstream reference for each entry. [Upstream licence](https://github.com/shadcn-ui/ui/blob/0e5b2e621a9ee4cf6a604bbe6c5c0d5b70561eb4/LICENSE.md) · [Component index](https://ui.shadcn.com/docs/components) · [Preset b3lCc2wXI](https://ui.shadcn.com/init?preset=b3lCc2wXI)

- The dashboard, sidebars and authentication forms follow the public blocks. The sample provider marks come from the login examples. Apple, GitHub, Google and Meta own their respective brands. [Blocks](https://ui.shadcn.com/blocks) · [Block sources](https://github.com/shadcn-ui/ui/tree/0e5b2e621a9ee4cf6a604bbe6c5c0d5b70561eb4/apps/v4/registry/bases/base/blocks) · [Cover illustration](https://github.com/shadcn-ui/ui/blob/0e5b2e621a9ee4cf6a604bbe6c5c0d5b70561eb4/apps/v4/public/placeholder.svg)
- The chart examples use the upstream sample data, labels and presentation. The native renderers use Qt Charts and QPainter. [Chart examples](https://ui.shadcn.com/charts)
- The five reading samples adapt shadcn/ui's Typeset fixtures to Qt rich text. [Typeset](https://ui.shadcn.com/typeset) · [Source fixtures](https://github.com/shadcn-ui/ui/tree/0e5b2e621a9ee4cf6a604bbe6c5c0d5b70561eb4/apps/v4/app/%28app%29/%28typeset%29/lib/fixtures)

## AI SDK documentation excerpt

Copyright 2023 Vercel, Inc. The Docs reader adapts text and code from the AI SDK UI Chatbot guide. The shadcn Typeset fixture selected and edited the material. Lyra Qt reformats it as native rich text for the gallery. The excerpt uses the Apache License 2.0. The package includes Vercel's copyright notice and the full licence. [Original guide](https://ai-sdk.dev/docs/ai-sdk-ui/chatbot) · [Vercel licence notice](https://github.com/vercel/ai/blob/main/LICENSE) · [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)

## Font and icons

- Inter. Copyright 2020 The Inter Project Authors. The bundled font uses the SIL Open Font License 1.1. [Inter](https://rsms.me/inter/) · [Font licence](https://github.com/google/fonts/blob/main/ofl/inter/OFL.txt)
- Phosphor Icons. Copyright 2023 Phosphor Icons. The library includes MIT-licensed icons and tinted variants. Lyra Qt provides the footprints and waves used in the activity tooltip. [Icon repository and licence](https://github.com/phosphor-icons/core)

The source package includes the shadcn, Phosphor and Inter licence texts in its `assets` directory.

## Article photographs

The two JPEGs in the Typeset article come from Unsplash. They retain the Unsplash License when included in a source copy or wheel. [Unsplash License](https://unsplash.com/license)

- `typeset-letterpress.jpg` reproduces the texture linked by the upstream article. [Source image](https://images.unsplash.com/photo-1629968417841-d87296c4205b)
- `typeset-paper.jpg` shows a recycled paper texture photographed by João Vítor Duarte. [Photograph and credit](https://unsplash.com/photos/white-textured-paper-or-plaster-surface-k4Lt0CjUnb0)

## Runtime dependencies

PySide6 provides the Qt for Python bindings. Qt and its modules have separate licensing terms. Qt Charts is available under GPLv3 or a Qt commercial licence. The gallery, dashboard, grouped bar component and Cartesian examples load Qt Charts. [Qt for Python licences](https://doc.qt.io/qtforpython-6/licenses.html) · [Qt Charts licences](https://doc.qt.io/qt-6/qtcharts-index.html#licenses)
