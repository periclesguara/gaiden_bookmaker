# Canonical EPUB chapter layout

Every opening chapter illustration occupies an image-only XHTML page. The next
spine document contains the chapter heading, the established space below it,
and the complete chapter prose. No title, caption, or prose shares the opening
image page. The image preserves its aspect ratio and is never cropped.

The master theme and renderer enforce
`illustration_opening_separate_xhtml: true`, including editions with an older
false override. The spine orders `chapter_NNN_opening.xhtml` immediately before
`chapter_NNN.xhtml`. Chapters without an opening illustration produce only the
text document. Authored inline illustrations retain their position.

Preview navigation follows these XHTML reading documents, never raw image
links. The visible contents link to the chapter heading. This presentation
contract does not alter Intake or Writer source selection or PrintBook layout.

Existing generated EPUB files remain unchanged. Regenerate the preview, review
and approve its new fingerprint, and export again to apply the canonical layout.
No database migration or manuscript modification is required.

Validation:

```bash
python web/manage.py test editorial.test_epub_reading_layout editorial.test_premium_epub --noinput
```
