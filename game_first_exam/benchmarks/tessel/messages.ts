// SPDX-License-Identifier: GPL-3.0-or-later
// esbuild does not run Lingui's compile-time macro. These untranslated
// descriptors are only UI labels; the engine does not consult them.
export const msg = (descriptor: {id: string; message: string}) => descriptor;
