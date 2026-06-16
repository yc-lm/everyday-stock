"""股票相关 API 路由"""
from typing import Optional, List
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, asc

from app.database import get_db
from app.models import StockBasic, StockSpot, StockIndicator
from app.schemas import (
    ApiResponse,
    StockBasicModel,
    StockSpotModel,
    StockListData,
    DashboardData,
    StockDetailData,
    StockStats,
    KlineItem,
    StockIndicatorsData,
    IndicatorItem,
    SimilarityResult,
)
from app.services.similarity import find_similar

router = APIRouter(prefix="/stock", tags=["股票"])


# ========== 辅助函数 ==========

def get_stock_name(db: Session, code: str) -> Optional[str]:
    """通过股票代码获取名称"""
    basic = db.query(StockBasic).filter(StockBasic.code == code).first()
    return basic.name if basic else None


def enrich_stock_spot(spot: StockSpot, db: Session) -> StockSpotModel:
    """为 StockSpot 添加 name 字段并映射字段名"""
    name = get_stock_name(db, spot.code)
    return StockSpotModel(
        date=spot.date,
        code=spot.code,
        name=name,
        close=spot.new_price,  # 收盘价映射
        changeRate=spot.change_rate,  # 涨跌幅映射
        changeAmount=spot.ups_downs,  # 涨跌额映射
        volume=spot.volume,
        turnover=spot.deal_amount,  # 成交额映射
        amplitude=spot.amplitude,
        turnoverrate=spot.turnoverrate,
        open=spot.open_price,  # 开盘价映射
        high=spot.high_price,  # 最高价映射
        low=spot.low_price,  # 最低价映射
        preClose=spot.pre_close_price,  # 昨收价映射
    )


# ========== API 端点 ==========

@router.get("/dashboard/", response_model=ApiResponse)
async def get_dashboard(db: Session = Depends(get_db)):
    """首页统计 API"""
    # 获取最新交易日期
    latest_spot = db.query(StockSpot).order_by(desc(StockSpot.date)).first()
    if not latest_spot:
        return ApiResponse(code=0, message="暂无数据", data=None)

    today = latest_spot.date

    # 获取当日所有股票数据
    today_stocks = db.query(StockSpot).filter(StockSpot.date == today).all()

    # 统计涨跌数量
    up_count = len([s for s in today_stocks if s.change_rate and s.change_rate > 0])
    down_count = len([s for s in today_stocks if s.change_rate and s.change_rate < 0])
    flat_count = len([s for s in today_stocks if s.change_rate == 0])

    # 计算总成交额
    total_amount = sum([s.deal_amount or 0 for s in today_stocks])

    # 获取涨幅榜TOP10
    top_gainers = (
        db.query(StockSpot)
        .filter(StockSpot.date == today, StockSpot.change_rate > 0)
        .order_by(desc(StockSpot.change_rate))
        .limit(10)
        .all()
    )

    # 获取跌幅榜TOP10
    top_losers = (
        db.query(StockSpot)
        .filter(StockSpot.date == today, StockSpot.change_rate < 0)
        .order_by(asc(StockSpot.change_rate))
        .limit(10)
        .all()
    )

    # 构建响应数据
    data = DashboardData(
        date=str(today),
        total=len(today_stocks),
        up_count=up_count,
        down_count=down_count,
        flat_count=flat_count,
        total_amount=int(total_amount),
        top_gainers=[enrich_stock_spot(s, db) for s in top_gainers],
        top_losers=[enrich_stock_spot(s, db) for s in top_losers],
    )

    return ApiResponse(code=0, message="success", data=data)


@router.get("/list/", response_model=ApiResponse)
async def get_stock_list(
    date: str = Query(..., description="交易日期（必填）"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    code: Optional[str] = Query(None, description="股票代码筛选"),
    name: Optional[str] = Query(None, description="股票名称筛选"),
    change_rate_min: Optional[float] = Query(None, description="涨跌幅最小值"),
    change_rate_max: Optional[float] = Query(None, description="涨跌幅最大值"),
    volume_min: Optional[int] = Query(None, description="成交量最小值"),
    volume_max: Optional[int] = Query(None, description="成交量最大值"),
    industry: Optional[str] = Query(None, description="行业筛选"),
    market: Optional[str] = Query(None, description="市场筛选"),
    amplitude_min: Optional[float] = Query(None, description="振幅最小值"),
    amplitude_max: Optional[float] = Query(None, description="振幅最大值"),
    turnoverrate_min: Optional[float] = Query(None, description="换手率最小值"),
    turnoverrate_max: Optional[float] = Query(None, description="换手率最大值"),
    order_by: str = Query("code", description="排序字段"),
    order: str = Query("asc", description="排序方向"),
    db: Session = Depends(get_db),
):
    """股票列表 API"""
    # 查询指定日期的股票数据
    query = db.query(StockSpot).filter(StockSpot.date == date)

    # 股票代码筛选
    if code:
        query = query.filter(StockSpot.code.contains(code))

    # 股票名称筛选
    if name:
        code_list = (
            db.query(StockBasic.code)
            .filter(StockBasic.name.contains(name))
            .all()
        )
        codes = [c[0] for c in code_list]
        query = query.filter(StockSpot.code.in_(codes))

    # 涨跌幅筛选
    if change_rate_min:
        query = query.filter(StockSpot.change_rate >= change_rate_min)
    if change_rate_max:
        query = query.filter(StockSpot.change_rate <= change_rate_max)

    # 成交量筛选
    if volume_min:
        query = query.filter(StockSpot.volume >= volume_min)
    if volume_max:
        query = query.filter(StockSpot.volume <= volume_max)

    # 行业筛选
    if industry:
        code_list = (
            db.query(StockBasic.code)
            .filter(StockBasic.industry == industry)
            .all()
        )
        codes = [c[0] for c in code_list]
        query = query.filter(StockSpot.code.in_(codes))

    # 市场筛选
    if market:
        code_list = (
            db.query(StockBasic.code)
            .filter(StockBasic.market == market)
            .all()
        )
        codes = [c[0] for c in code_list]
        query = query.filter(StockSpot.code.in_(codes))

    # 振幅筛选
    if amplitude_min:
        query = query.filter(StockSpot.amplitude >= amplitude_min)
    if amplitude_max:
        query = query.filter(StockSpot.amplitude <= amplitude_max)

    # 换手率筛选
    if turnoverrate_min:
        query = query.filter(StockSpot.turnoverrate >= turnoverrate_min)
    if turnoverrate_max:
        query = query.filter(StockSpot.turnoverrate <= turnoverrate_max)

    # 排序
    valid_fields = [
        "code",
        "new_price",
        "change_rate",
        "ups_downs",
        "volume",
        "deal_amount",
        "amplitude",
        "turnoverrate",
    ]
    if order_by not in valid_fields:
        order_by = "code"

    order_func = desc if order == "desc" else asc
    query = query.order_by(order_func(order_by))

    # 统计总数
    total = query.count()

    # 分页
    stocks = query.offset((page - 1) * page_size).limit(page_size).all()

    # 构建响应数据
    data = StockListData(
        total=total,
        page=page,
        page_size=page_size,
        list=[enrich_stock_spot(s, db) for s in stocks],
    )

    return ApiResponse(code=0, message="success", data=data)


@router.get("/detail/{code}/", response_model=ApiResponse)
async def get_stock_detail(
    code: str,
    days: int = Query(30, ge=1, le=365, description="历史数据天数"),
    db: Session = Depends(get_db),
):
    """股票详情 API"""
    # 获取股票基础信息
    basic = db.query(StockBasic).filter(StockBasic.code == code).first()
    if not basic:
        raise HTTPException(status_code=404, detail=f"股票代码 {code} 不存在")

    # 获取最新行情
    today_spot = (
        db.query(StockSpot)
        .filter(StockSpot.code == code)
        .order_by(desc(StockSpot.date))
        .first()
    )

    # 获取历史数据（先按降序获取最近N条，然后反转为升序）
    history_spots_desc = (
        db.query(StockSpot)
        .filter(StockSpot.code == code)
        .order_by(desc(StockSpot.date))
        .limit(days)
        .all()
    )
    # 反转列表，使旧数据在前，新数据在后
    history_spots = list(reversed(history_spots_desc))

    # 获取技术指标数据（均线）
    history_dates = [spot.date for spot in history_spots]
    indicators = (
        db.query(StockIndicator)
        .filter(StockIndicator.code == code, StockIndicator.date.in_(history_dates))
        .all()
    )
    indicator_dict = {ind.date: ind for ind in indicators}

    # 构建K线数据（合并均线）
    kline_items = []
    for spot in history_spots:
        kline_item = KlineItem(
            date=spot.date,
            open=spot.open_price,
            high=spot.high_price,
            low=spot.low_price,
            close=spot.new_price,
            volume=spot.volume,
            change_rate=spot.change_rate,
            change_amount=spot.ups_downs,
        )
        # 添加均线数据
        if spot.date in indicator_dict:
            ind = indicator_dict[spot.date]
            kline_item.ma5 = ind.ma5
            kline_item.ma10 = ind.ma10
            kline_item.ma20 = ind.ma20
            kline_item.ma50 = ind.ma50
            kline_item.ma200 = ind.ma200
        kline_items.append(kline_item)

    # 计算统计指标
    all_spots = (
        db.query(StockSpot)
        .filter(StockSpot.code == code)
        .order_by(asc(StockSpot.date))
        .all()
    )

    # 平均值
    avg_volume = sum([s.volume or 0 for s in all_spots]) / len(all_spots) if all_spots else 0
    avg_turnoverrate = (
        sum([s.turnoverrate or 0 for s in all_spots]) / len(all_spots) if all_spots else 0
    )

    # 最大和最小涨跌幅
    max_change_rate = max([s.change_rate or 0 for s in all_spots]) if all_spots else 0
    min_change_rate = min([s.change_rate or 0 for s in all_spots]) if all_spots else 0

    # 总涨跌幅
    total_change_rate = 0
    if all_spots:
        first_spot = all_spots[0]
        last_spot = all_spots[-1]
        if first_spot.pre_close_price:
            total_change_rate = (
                (last_spot.new_price - first_spot.pre_close_price)
                / first_spot.pre_close_price
                * 100
            )

    stats = StockStats(
        avg_volume=int(avg_volume),
        avg_turnoverrate=round(avg_turnoverrate, 2),
        max_change_rate=round(max_change_rate, 2),
        min_change_rate=round(min_change_rate, 2),
        total_change_rate=round(total_change_rate, 2),
    )

    # 构建响应数据
    data = StockDetailData(
        basic=StockBasicModel.from_orm(basic),
        today=enrich_stock_spot(today_spot, db) if today_spot else None,
        kline=kline_items,
        stats=stats,
    )

    return ApiResponse(code=0, message="success", data=data)


@router.get("/indicators/{code}/", response_model=ApiResponse)
async def get_stock_indicators(
    code: str,
    days: int = Query(120, ge=1, le=365, description="返回天数"),
    db: Session = Depends(get_db),
):
    """股票技术指标数据 API"""
    # 获取股票基础信息
    basic = db.query(StockBasic).filter(StockBasic.code == code).first()
    if not basic:
        raise HTTPException(status_code=404, detail=f"股票代码 {code} 不存在")

    # 获取历史K线数据（OHLCV）
    history_spots_desc = (
        db.query(StockSpot)
        .filter(StockSpot.code == code)
        .order_by(desc(StockSpot.date))
        .limit(days)
        .all()
    )
    history_spots = list(reversed(history_spots_desc))

    # 获取指标数据
    history_dates = [spot.date for spot in history_spots]
    indicator_records = (
        db.query(StockIndicator)
        .filter(StockIndicator.code == code, StockIndicator.date.in_(history_dates))
        .order_by(StockIndicator.date.asc())
        .all()
    )
    indicator_dict = {ind.date: ind for ind in indicator_records}

    # 构建K线数据（含主图叠加指标）
    kline_items = []
    for spot in history_spots:
        kline_item = {
            'date': spot.date,
            'open': spot.open_price,
            'high': spot.high_price,
            'low': spot.low_price,
            'close': spot.new_price,
            'volume': spot.volume,
            'change_rate': spot.change_rate,
        }
        if spot.date in indicator_dict:
            ind = indicator_dict[spot.date]
            kline_item['ma5'] = ind.ma5
            kline_item['ma10'] = ind.ma10
            kline_item['ma20'] = ind.ma20
            kline_item['ma50'] = ind.ma50
            kline_item['ma200'] = ind.ma200
            kline_item['boll_ub'] = ind.boll_ub
            kline_item['boll'] = ind.boll
            kline_item['boll_lb'] = ind.boll_lb
            kline_item['sar'] = ind.sar
            kline_item['ene_ue'] = ind.ene_ue
            kline_item['ene'] = ind.ene
            kline_item['ene_le'] = ind.ene_le
        kline_items.append(kline_item)

    # 构建指标数据列表
    indicator_items = []
    for ind in indicator_records:
        indicator_items.append(IndicatorItem.from_orm(ind))

    data = StockIndicatorsData(
        code=code,
        name=basic.name,
        kline=kline_items,
        indicators=indicator_items,
    )

    return ApiResponse(code=0, message="success", data=data)


@router.get("/basic/", response_model=ApiResponse)
async def get_stock_basic(db: Session = Depends(get_db)):
    """股票基础信息 API"""
    # 获取所有股票
    stocks = db.query(StockBasic).order_by(StockBasic.code).all()

    # 构建响应数据
    data = [StockBasicModel.from_orm(s) for s in stocks]

    return ApiResponse(code=0, message="success", data=data)


@router.get("/similar/{code}/", response_model=ApiResponse)
async def get_similar_kline(
    code: str,
    window: int = Query(20, ge=5, le=120, description="形态窗口 N"),
    top_k: int = Query(10, ge=1, le=50, description="展示匹配数"),
    sample_size: int = Query(50, ge=1, le=500, description="聚合统计取样数"),
    include_volume: bool = Query(False, description="量能开关"),
    db: Session = Depends(get_db),
):
    """相似K线 API：检索全市场历史相似形态，预测后续 5 日。"""
    basic = db.query(StockBasic).filter(StockBasic.code == code).first()
    if not basic:
        raise HTTPException(status_code=404, detail=f"股票代码 {code} 不存在")

    result = find_similar(
        db, code=code, window=window, top_k=top_k,
        sample_size=sample_size, include_volume=include_volume,
    )
    return ApiResponse(code=0, message="success", data=result)