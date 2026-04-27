from __future__ import annotations

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from astropy.table import Table

from asdf_firefly.data_products import (
    discover_objects,
    export_image,
    export_table,
    list_image_objects,
    list_table_objects,
)
from asdf_firefly.firefly import FireflyConfig, keep_or_cleanup, load_firefly_config


class DataProductTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.root = Path(self.tempdir.name)
        self.tree = {
            "catalog": Table({"flux": [1.0, 2.0]}),
            "dq_summary": np.array([(1, 2)], dtype=[("x", "i4"), ("y", "i4")]),
            "data": np.arange(4, dtype=np.float32).reshape(2, 2),
        }

    def test_discover_objects_finds_tables_and_images(self) -> None:
        objects = discover_objects(self.tree)
        kinds = {(obj.path, obj.kind) for obj in objects}
        self.assertIn(("/catalog", "table"), kinds)
        self.assertIn(("/dq_summary", "table"), kinds)
        self.assertIn(("/data", "image"), kinds)

    def test_export_table_writes_file(self) -> None:
        output = self.root / "catalog.ecsv"
        path = export_table(self.tree["catalog"], output)
        self.assertTrue(path.exists())

    def test_export_image_writes_fits(self) -> None:
        output = self.root / "data.fits"
        path = export_image(self.tree["data"], output)
        self.assertTrue(path.exists())

    def test_list_helpers_filter_by_kind(self) -> None:
        tables = list_table_objects(self.tree)
        images = list_image_objects(self.tree)
        self.assertEqual({obj.kind for obj in tables}, {"table"})
        self.assertEqual({obj.kind for obj in images}, {"image"})

    def test_firefly_config_reads_environment(self) -> None:
        with unittest.mock.patch.dict(
            os.environ,
            {
                "ASDF_FIREFLY_URL": "http://localhost:8080/firefly",
                "ASDF_FIREFLY_KEEP_TEMP": "1",
            },
            clear=False,
        ):
            config = load_firefly_config()

        self.assertEqual(
            config,
            FireflyConfig(url="http://localhost:8080/firefly", keep_temp=True),
        )

    def test_keep_or_cleanup_defers_cleanup_for_default_mode(self) -> None:
        path = self.root / "temp.txt"
        path.write_text("x")
        with unittest.mock.patch("atexit.register") as register:
            keep_or_cleanup(path, keep=False)
        register.assert_called_once()


if __name__ == "__main__":
    unittest.main()
