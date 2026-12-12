from decimal import Decimal
from unittest.mock import AsyncMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.exception.database import DatabaseException
from app.schema.product import ProductCreate
from app.schema.sku import SkuCreate, SkuUpdate
from app.service.product_service import ProductService
from app.service.sku_service import SkuService
from app.service.upload_service import UploadService

OLD_KEY = "uploads/2026/12/10/5c0295260fee48b897c3e98d57b7d6ea.png"
NEW_KEY = "uploads/2026/12/12/80d99fecc3c04a14b5976f9a9aadcf31.png"
OTHER_KEY = "uploads/2026/12/11/11111111111111111111111111111111.png"


def _sku_data(**kwargs):
    defaults = {
        "sku_code": "SKU-TEST-001",
        "price": Decimal("99.99"),
        "stock": 100,
        "attrs": {"color": "红色", "size": "L"},
        "image_url": "https://example.com/img.jpg",
        "image_key": OLD_KEY,
    }
    defaults.update(kwargs)
    return SkuCreate(**defaults)


@pytest.fixture
def delete_object_spy(monkeypatch):
    """替换 OSS 删除方法，断言是否被调用、删的是哪个 key"""
    spy = AsyncMock()
    monkeypatch.setattr(UploadService, "delete_object", spy)
    return spy


async def _create_sku(db_session: AsyncSession, sku_code: str, image_key: str):
    product_svc = ProductService(db_session)
    product = await product_svc.create_product(ProductCreate(name=f"商品-{sku_code}"))
    sku_svc = SkuService(db_session)
    created = await sku_svc.create_sku(
        product.id,
        _sku_data(
            sku_code=sku_code,
            image_key=image_key,
            image_url=f"https://example.com/{image_key}",
        ),
    )
    assert created is not None
    return created


class TestCreateSku:
    @pytest.mark.smoke
    async def test_create_success(self, db_session: AsyncSession):
        product_svc = ProductService(db_session)
        product = await product_svc.create_product(ProductCreate(name="测试商品"))

        svc = SkuService(db_session)
        result = await svc.create_sku(product.id, _sku_data())
        assert result is not None
        assert result.sku_code == "SKU-TEST-001"
        assert result.price == Decimal("99.99")
        assert result.stock == 100
        assert result.attrs == {"color": "红色", "size": "L"}
        assert result.product_id == product.id

    async def test_create_product_not_found(self, db_session: AsyncSession):
        svc = SkuService(db_session)
        result = await svc.create_sku(99999, _sku_data())
        assert result is None

    async def test_create_duplicate_sku_code(self, db_session: AsyncSession):
        product_svc = ProductService(db_session)
        product = await product_svc.create_product(ProductCreate(name="商品"))

        svc = SkuService(db_session)
        await svc.create_sku(product.id, _sku_data(sku_code="DUP-CODE"))
        with pytest.raises(DatabaseException):
            await svc.create_sku(product.id, _sku_data(sku_code="DUP-CODE"))


class TestGetSku:
    async def test_get_found(self, db_session: AsyncSession):
        product_svc = ProductService(db_session)
        product = await product_svc.create_product(ProductCreate(name="商品"))
        sku_svc = SkuService(db_session)
        created = await sku_svc.create_sku(product.id, _sku_data(sku_code="GET-001"))

        result = await sku_svc.get_sku(created.id)
        assert result is not None
        assert result.sku_code == "GET-001"
        assert result.product_id == product.id

    async def test_get_not_found(self, db_session: AsyncSession):
        svc = SkuService(db_session)
        result = await svc.get_sku(99999)
        assert result is None


class TestListSkus:
    async def test_list_empty(self, db_session: AsyncSession):
        product_svc = ProductService(db_session)
        product = await product_svc.create_product(ProductCreate(name="无SKU商品"))

        svc = SkuService(db_session)
        result = await svc.list_skus(product.id)
        assert result == []

    async def test_list_with_data(self, db_session: AsyncSession):
        product_svc = ProductService(db_session)
        product = await product_svc.create_product(ProductCreate(name="有SKU商品"))

        svc = SkuService(db_session)
        await svc.create_sku(product.id, _sku_data(sku_code="A001"))
        await svc.create_sku(product.id, _sku_data(sku_code="A002"))

        result = await svc.list_skus(product.id)
        assert len(result) == 2


class TestUpdateSku:
    async def test_update_success(self, db_session: AsyncSession, delete_object_spy):
        product_svc = ProductService(db_session)
        product = await product_svc.create_product(ProductCreate(name="商品"))
        sku_svc = SkuService(db_session)
        created = await sku_svc.create_sku(
            product.id, _sku_data(sku_code="UPD-001", price=Decimal("10.00"))
        )

        result = await sku_svc.update_sku(
            created.id, SkuUpdate(price=Decimal("20.00"), stock=50)
        )
        assert result is not None
        assert result.price == Decimal("20.00")
        assert result.stock == 50
        assert result.sku_code == "UPD-001"
        # 图片没变，不应触发 OSS 删除
        delete_object_spy.assert_not_awaited()

    async def test_update_not_found(self, db_session: AsyncSession):
        svc = SkuService(db_session)
        result = await svc.update_sku(99999, SkuUpdate(price=Decimal("1.00")))
        assert result is None

    async def test_update_image_deletes_old_key_when_unreferenced(
        self, db_session: AsyncSession, delete_object_spy
    ):
        """换图后旧 key 没有任何引用：应删除旧 key，且只删旧 key"""
        created = await _create_sku(db_session, "IMG-001", OLD_KEY)
        sku_svc = SkuService(db_session)

        result = await sku_svc.update_sku(
            created.id,
            SkuUpdate(
                image_key=NEW_KEY,
                image_url=f"https://example.com/{NEW_KEY}",
            ),
        )

        assert result is not None
        assert result.image_key == NEW_KEY
        delete_object_spy.assert_awaited_once_with(OLD_KEY)

    async def test_update_image_keeps_old_key_when_still_referenced(
        self, db_session: AsyncSession, delete_object_spy
    ):
        """旧 key 还被另一个 SKU 引用：不能删除"""
        await _create_sku(db_session, "IMG-002", OLD_KEY)
        created = await _create_sku(db_session, "IMG-003", OLD_KEY)
        sku_svc = SkuService(db_session)

        result = await sku_svc.update_sku(
            created.id,
            SkuUpdate(
                image_key=NEW_KEY,
                image_url=f"https://example.com/{NEW_KEY}",
            ),
        )

        assert result is not None
        assert result.image_key == NEW_KEY
        delete_object_spy.assert_not_awaited()

    async def test_update_image_keeps_shared_old_key_and_never_deletes_new_key(
        self, db_session: AsyncSession, delete_object_spy
    ):
        """旧 key 仍被引用、新 key 也被别人引用：两者都不能删"""
        await _create_sku(db_session, "IMG-004", OLD_KEY)
        created = await _create_sku(db_session, "IMG-005", OLD_KEY)
        await _create_sku(db_session, "IMG-006", NEW_KEY)
        sku_svc = SkuService(db_session)

        result = await sku_svc.update_sku(
            created.id,
            SkuUpdate(
                image_key=NEW_KEY,
                image_url=f"https://example.com/{NEW_KEY}",
            ),
        )

        assert result is not None
        assert result.image_key == NEW_KEY
        delete_object_spy.assert_not_awaited()

    async def test_update_image_delete_failure_does_not_break_update(
        self, db_session: AsyncSession, monkeypatch
    ):
        """OSS 删除抛异常时，更新本身仍要成功"""
        failing = AsyncMock(side_effect=RuntimeError("oss boom"))
        monkeypatch.setattr(UploadService, "delete_object", failing)

        created = await _create_sku(db_session, "IMG-007", OLD_KEY)
        sku_svc = SkuService(db_session)

        result = await sku_svc.update_sku(
            created.id,
            SkuUpdate(
                image_key=NEW_KEY,
                image_url=f"https://example.com/{NEW_KEY}",
            ),
        )

        assert result is not None
        assert result.image_key == NEW_KEY


class TestImageKeyReferLen:
    async def test_refer_len_counts_matching_sku(self, db_session: AsyncSession):
        await _create_sku(db_session, "REF-001", OLD_KEY)
        await _create_sku(db_session, "REF-002", OLD_KEY)
        await _create_sku(db_session, "REF-003", OTHER_KEY)
        sku_svc = SkuService(db_session)

        assert await sku_svc.get_image_key_refer_len(OLD_KEY) == 2
        assert await sku_svc.get_image_key_refer_len(OTHER_KEY) == 1
        assert await sku_svc.get_image_key_refer_len(NEW_KEY) == 0


class TestDeleteSku:
    async def test_delete_success(self, db_session: AsyncSession):
        product_svc = ProductService(db_session)
        product = await product_svc.create_product(ProductCreate(name="商品"))
        sku_svc = SkuService(db_session)
        created = await sku_svc.create_sku(product.id, _sku_data(sku_code="DEL-001"))

        deleted = await sku_svc.delete_sku(created.id)
        assert deleted is True
        result = await sku_svc.get_sku(created.id)
        assert result is None

    async def test_delete_not_found(self, db_session: AsyncSession):
        svc = SkuService(db_session)
        deleted = await svc.delete_sku(99999)
        assert deleted is False


class TestUpdateStock:
    async def test_update_stock_success(self, db_session: AsyncSession):
        product_svc = ProductService(db_session)
        product = await product_svc.create_product(ProductCreate(name="商品"))
        sku_svc = SkuService(db_session)
        created = await sku_svc.create_sku(
            product.id, _sku_data(sku_code="STK-001", stock=10)
        )

        result = await sku_svc.update_stock(created.id, 200)
        assert result is not None
        assert result.stock == 200

    async def test_update_stock_not_found(self, db_session: AsyncSession):
        svc = SkuService(db_session)
        result = await svc.update_stock(99999, 100)
        assert result is None
