from sqlalchemy import exc as sa_exc, select, func

from app.model.product import Product
from app.model.sku import Sku
from app.schema.sku import SkuCreate, SkuResponse, SkuUpdate
from app.service.base import BaseService
from app.exception.database import DatabaseException
from app.service.upload_service import UploadService


class SkuService(BaseService):
    async def create_sku(self, product_id: int, data: SkuCreate) -> SkuResponse | None:
        """为指定商品创建SKU"""
        product = await self.db.get(Product, product_id)
        if product is None:
            return None

        sku = Sku(
            product_id=product_id,
            sku_code=data.sku_code,
            price=data.price,
            stock=data.stock,
            attrs=data.attrs,
            image_url=data.image_url,
            image_key=data.image_key,
        )
        self.db.add(sku)
        try:
            await self.db.flush()
        except sa_exc.IntegrityError as e:
            raise DatabaseException(
                message="SKU编码重复",
                detail=str(e),
                original_exception=e,
            ) from e
        await self.db.refresh(sku)
        await self.db.commit()
        return SkuResponse.model_validate(sku)

    async def get_sku(self, sku_id: int) -> SkuResponse | None:
        """根据ID获取SKU详情"""
        stmt = select(Sku).where(Sku.id == sku_id)
        result = await self.db.execute(stmt)
        sku = result.scalar_one_or_none()
        if sku is None:
            return None
        return SkuResponse.model_validate(sku)

    async def list_skus(self, product_id: int) -> list[SkuResponse]:
        """获取指定商品下的所有SKU"""
        stmt = select(Sku).where(Sku.product_id == product_id)
        result = await self.db.execute(stmt)
        return [SkuResponse.model_validate(s) for s in result.scalars().all()]

    async def get_image_key_refer_len(self, image_key: str | None) -> int:
        """查询sku列表中引用image_key的sku数量"""
        stmt = select(func.count()).select_from(Sku).where(Sku.image_key == image_key)
        return await self.db.scalar(stmt) or 0

    async def update_sku(self, sku_id: int, data: SkuUpdate) -> SkuResponse | None:
        """更新SKU信息，仅更新传入的字段"""
        sku = await self._get_sku_orm(sku_id)

        if sku is None:
            return None

        old_image_key = sku.image_key

        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(sku, key, value)

        try:
            await self.db.flush()
        except sa_exc.IntegrityError as e:
            raise DatabaseException(
                message="SKU编码重复",
                detail=str(e),
                original_exception=e,
            ) from e
        await self.db.refresh(sku)
        await self.db.commit()
        if old_image_key and old_image_key != sku.image_key:
            image_key_refer_len = await self.get_image_key_refer_len(old_image_key)
            if image_key_refer_len == 0:
                try:
                    await UploadService(self.db).delete_object(old_image_key)
                except Exception:
                    # OSS 删除失败不应影响更新结果，记录告警即可
                    pass
        return SkuResponse.model_validate(sku)

    async def delete_sku(self, sku_id: int) -> bool:
        """删除SKU"""
        sku = await self._get_sku_orm(sku_id)
        if sku is None:
            return False
        await self.db.delete(sku)
        await self.db.flush()
        await self.db.commit()
        return True

    async def update_stock(self, sku_id: int, quantity: int) -> SkuResponse | None:
        """设置SKU库存为指定数量"""
        sku = await self._get_sku_orm(sku_id)
        if sku is None:
            return None
        sku.stock = quantity
        await self.db.flush()
        await self.db.refresh(sku)
        await self.db.commit()
        return SkuResponse.model_validate(sku)

    async def _get_sku_orm(self, sku_id: int) -> Sku | None:
        """内部方法：获取 ORM 对象，用于更新/删除"""
        stmt = select(Sku).where(Sku.id == sku_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
