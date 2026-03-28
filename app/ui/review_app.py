from __future__ import annotations

import json
import tempfile
from pathlib import Path

import streamlit as st

from app.config import load_config
from app.core.image_io import load_image_cv
from app.core.manifest import load_manifest, save_manifest
from app.pipeline.make_masks import build_manifest_mask
from app.pipeline.render_text import render_page
from app.pipeline.restore_background import restore_regions
from app.pipeline.validate_output import validate_images

st.set_page_config(page_title="Comic Localizer Review", layout="wide")
st.title("Comic Localizer Review")

uploaded_image = st.file_uploader("Upload page image", type=["png", "jpg", "jpeg", "webp"])
uploaded_manifest = st.file_uploader("Upload manifest JSON", type=["json"])
config = load_config()

if uploaded_image and uploaded_manifest:
    with tempfile.TemporaryDirectory() as tmpdir_name:
        tmpdir = Path(tmpdir_name)
        image_path = tmpdir / uploaded_image.name
        manifest_path = tmpdir / uploaded_manifest.name
        image_path.write_bytes(uploaded_image.getvalue())
        manifest_path.write_bytes(uploaded_manifest.getvalue())

        image = load_image_cv(image_path)
        manifest = load_manifest(manifest_path)

        st.subheader("Detected Regions")
        for index, region in enumerate(manifest.regions):
            with st.expander(f"{region.id}: {region.source_text[:40] or '(empty)'}", expanded=index == 0):
                region.replace = st.checkbox(f"Replace {region.id}", value=region.replace, key=f"replace_{region.id}")
                region.source_text = st.text_input(f"Source text {region.id}", value=region.source_text, key=f"source_{region.id}")
                region.translated_text = st.text_input(f"Translated text {region.id}", value=region.translated_text, key=f"translated_{region.id}")
                polygon_value = st.text_area(f"Placement polygon {region.id}", value=json.dumps(region.placement_polygon), key=f"polygon_{region.id}")
                try:
                    polygon = json.loads(polygon_value)
                    region.placement_polygon = polygon
                    region.erase_polygon = polygon
                except json.JSONDecodeError:
                    st.warning("Polygon JSON is invalid; keeping previous value.")

        masks_combined, masks = build_manifest_mask(image, manifest, config)
        restored, _ = restore_regions(image, manifest, masks, config)
        rendered, _, _ = render_page(image, manifest, config)
        report = validate_images(image, rendered, manifest, config)

        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Restored Background")
            st.image(restored[:, :, ::-1], channels="RGB")
        with col2:
            st.subheader("Rendered Output")
            st.image(rendered[:, :, ::-1], channels="RGB")

        st.subheader("Validation Report")
        st.json(report.model_dump(mode="json"))

        if st.button("Export Manifest"):
            save_manifest(manifest, manifest_path)
            st.success(f"Saved manifest to {manifest_path}")

        st.subheader("Mask Preview")
        st.image(masks_combined, clamp=True)
else:
    st.info("Upload an image and a manifest to start reviewing edits.")
