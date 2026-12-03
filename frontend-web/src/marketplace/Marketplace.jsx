import React, { useEffect, useMemo, useState } from 'react';
import { ArrowDownRight, ArrowRight, Boxes, ChartNoAxesColumn, ChevronDown, Compass, LayoutDashboard, LogOut, MapPin, MessageSquareText, Package, ShieldCheck, Store, UserRound, Users } from 'lucide-react';
import { Link, NavLink, Route, Routes, useLocation, useParams } from 'react-router-dom';
import Artwork from './Artwork';
import ProductMedia from './ProductMedia';
import ReviewReader from './ReviewReader';
import { Pagination, usePagination } from './Pagination';
import MarketplaceAdmin from './MarketplaceAdmin';
import { categories, money, sources } from './marketConfig';
import { api } from '../lib/api';
import { useAuth } from '../contexts/AuthContext';
import { readProductReviews } from './marketApi';
import { Empty, matches, Missing, PageHeading, SearchField } from './MarketplaceUi';
import './marketplace.css';
import './catalog-additions.css';
import './review-audit.css';
import ReviewTrust from './ReviewTrust';
import { verificationLink } from './reviewLinks';

const base = '/marketplace';
const admin = base + '/admin';
const mainNav = [['Khám phá', base, Compass], ['Cửa hàng', base + '/shops', Store], ['Sản phẩm', base + '/products', Package]];
const adminNav = [
  ['Tổng quan', admin, LayoutDashboard], ['Cửa hàng', admin + '/shops', Store],
  ['Sản phẩm', admin + '/products', Package], ['Bình luận', admin + '/reviews', MessageSquareText],
  ['Người dùng', admin + '/users', Users], ['Vai trò', admin + '/roles', ShieldCheck],
  ['Phân tích review', admin + '/analysis', ChartNoAxesColumn],
  ['Tài khoản đáng ngờ', admin + '/reviewers', ShieldCheck],
];

function Navigation({ items }) {
  return items.map(([label, to, Icon]) => <NavLink key={to} to={to} end>
    <Icon size={17} aria-hidden="true" /> {label}
  </NavLink>);
}

function StoreShell({ children, isAdmin, storageError }) {
  const { user, logout, roleLabel } = useAuth();
  const displayName = user?.display_name || user?.name || user?.email?.split('@')[0] || 'Tài khoản';
  const initials = displayName.replace(/[^\p{L}\p{N}]/gu, '').slice(0, 2).toUpperCase();
  const canManage = ['admin', 'engineer', 'seller'].includes(user?.role);
  return <div className="mk">
    <header className="mk-header">
      <div className="mk-header-inner">
        <Link to={base} className="mk-brand">
          <span className="mk-brand-mark"><Boxes size={22} aria-hidden="true" /></span>
          <span>FRD <strong>Market</strong></span>
        </Link>
        <nav className="mk-main-nav" aria-label="Marketplace"><Navigation items={mainNav} /><Link to="/review-check">Kiểm tra đánh giá</Link><Link to="/history">Lịch sử</Link></nav>
        <div className="mk-header-actions">
          {(canManage || isAdmin) && <Link className="mk-workspace-link" to={isAdmin ? base : admin}>{isAdmin ? <Store size={17} /> : <LayoutDashboard size={17} />}{isAdmin ? 'Marketplace' : 'Quản trị'}</Link>}
          {user ? <details className="mk-account-menu" onKeyDown={event => { if (event.key === 'Escape') event.currentTarget.open = false; }}>
            <summary aria-label="Mở menu tài khoản"><span className="mk-account-avatar">{initials}</span><span className="mk-account-caption"><strong>{displayName}</strong><small>{roleLabel}</small></span><ChevronDown size={15} className="mk-account-chevron" /></summary>
            <div className="mk-account-dropdown"><div className="mk-account-identity"><strong>{displayName}</strong><span>{user.email}</span><small>{roleLabel}</small></div>
              <Link to="/account" onClick={event => { event.currentTarget.closest('details').open = false; }}><UserRound size={17} /> Tài khoản của tôi</Link>
              <Link to="/history" onClick={event => { event.currentTarget.closest('details').open = false; }}><ChartNoAxesColumn size={17} /> Lịch sử phân tích</Link>
              <button onClick={logout}><LogOut size={17} /> Đăng xuất</button>
            </div></details> : <Link className="mk-button" to="/login"><UserRound size={17} /> Đăng nhập</Link>}
        </div>
      </div>
    </header>
    {storageError && <div className="mk-storage" role="alert">Bộ nhớ trình duyệt không khả dụng. Thay đổi chỉ được giữ trong phiên này.</div>}
    {isAdmin ? <div className="mk-admin-layout">
      <aside className="mk-sidebar"><span className="mk-eyebrow">KHÔNG GIAN QUẢN TRỊ</span><nav aria-label="Quản trị"><Navigation items={adminNav.filter(([,to])=>user?.role==='admin' || !['/marketplace/admin/users',...(user?.role==='engineer'?['/marketplace/admin/shops','/marketplace/admin/products']:['/marketplace/admin/reviews'])].includes(to))} /></nav></aside>
      <main className="mk-admin-main">{children}</main>
    </div> : <main className="mk-container">{children}</main>}
    <footer className="mk-footer"><div><strong>FRD Market</strong><Link to="/review-check">Kiểm tra đánh giá <ArrowRight size={15} /></Link></div></footer>
  </div>;
}

function SectionHeading({ title, detail, to, link }) {
  return <div className="mk-section-heading"><div><h2>{title}</h2>{detail && <p>{detail}</p>}</div>
    {to && <Link className="mk-text-link" to={to}>{link} <ArrowRight size={16} /></Link>}
  </div>;
}

function ShopCard({ shop, count }) {
  return <Link className="mk-shop-card" to={base + '/shops/' + shop.id}>
    <div className="mk-shop-symbol"><Store size={25} /></div>
    <div><h3>{shop.name}</h3><p>{shop.category}</p><p><MapPin size={14} /> {shop.city} · {count} sản phẩm</p></div>
    <ArrowRight size={18} className="mk-card-arrow" />
  </Link>;
}

function ProductCard({ product, shop }) {
  return <Link to={base + '/products/' + product.id} className="mk-product-card">
    <Artwork variant={product.art} image={product.image} />
    <div className="mk-card-info"><span className="mk-eyebrow">{product.category}</span><h3>{product.name}</h3>
      <p>{shop?.name}</p><div className="mk-sales">{product.bestseller && <span className="mk-bestseller">Bán chạy</span>}<span>Đã bán {(product.sold || 0).toLocaleString('vi-VN')} · {(product.reviewCount || 0).toLocaleString('vi-VN')} bình luận</span></div><div className="mk-card-bottom"><strong>{money(product.price)}</strong><ArrowRight size={18} /></div>
    </div>
  </Link>;
}

function ProductGrid({ items, shops }) {
  const pager = usePagination(items);
  return items.length ? <><div className="mk-product-grid">{pager.items.map(product =>
    <ProductCard key={product.id} product={product} shop={shops.find(shop => shop.id === product.shopId)} />
  )}</div>{items.length > 24 && <Pagination total={items.length} page={pager.page} onChange={pager.setPage} />}</> : <Empty title="Không tìm thấy sản phẩm" detail="Thử thay đổi từ khóa hoặc bộ lọc." />;
}

function Home({ shops, products, reviews, reviewTotal }) {
  return <>
    <section className="mk-hero">
      <div className="mk-hero-copy"><span className="mk-kicker"><span /> FRD MARKET</span>
        <h1>Khám phá sản phẩm.<br /><em>Hiểu rõ đánh giá.</em></h1>
        <p>Khám phá cửa hàng, xem sản phẩm và đọc bình luận có ghi rõ nguồn.</p>
        <div className="mk-actions"><Link className="mk-button mk-button-cream" to={base + '/products'}>Khám phá sản phẩm <ArrowRight size={17} /></Link>
          <Link className="mk-hero-link" to={base + '/shops'}>Xem cửa hàng <ArrowDownRight size={17} /></Link></div>
      </div>
      <div className="mk-hero-visual"><Artwork variant={products[0]?.art} /><span><span>01 / SẢN PHẨM NỔI BẬT</span><strong>{products[0]?.name}</strong></span></div>
    </section>
    <div className="mk-home-meta"><span><Store size={18} /> <strong>{shops.length}</strong> cửa hàng</span><span><Package size={18} /> <strong>{products.length}</strong> sản phẩm</span><span><MessageSquareText size={18} /> <strong>{(reviewTotal ?? reviews.length).toLocaleString('vi-VN')}</strong> bình luận hiển thị</span><span><ShieldCheck size={18} /> Nguồn đánh giá được gắn nhãn</span></div>
    <section className="mk-section"><SectionHeading title="Sản phẩm nổi bật" detail="Khám phá sản phẩm từ các cửa hàng trên FRD Market." to={base + '/products'} link="Tất cả sản phẩm" /><ProductGrid items={products.filter(product => product.bestseller).filter((product, index, all) => all.findIndex(item => item.category === product.category) === index)} shops={shops} /></section>
    <section className="mk-section"><SectionHeading title="Khám phá cửa hàng" to={base + '/shops'} link="Tất cả cửa hàng" />
      <div className="mk-shop-grid">{shops.slice(0, 3).map(shop => <ShopCard key={shop.id} shop={shop} count={products.filter(p => p.shopId === shop.id).length} />)}</div>
      {!shops.length && <Empty title="Chưa có cửa hàng đang hoạt động" />}
    </section>
  </>;
}

function ShopDirectory({ shops, products }) {
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState('');
  const visible = shops.filter(shop => (!category || shop.category === category) && matches(query, shop.name, shop.city, shop.description));
  return <><PageHeading eyebrow="MARKETPLACE / CỬA HÀNG" title="Danh sách cửa hàng" detail="Tìm cửa hàng và xem danh mục sản phẩm của từng shop." />
    <div className="mk-filter-bar"><SearchField label="Tìm cửa hàng" query={query} setQuery={setQuery} /><select aria-label="Ngành hàng cửa hàng" value={category} onChange={event => setCategory(event.target.value)}><option value="">Mọi ngành hàng</option>{categories.map(item => <option key={item}>{item}</option>)}</select><span>{visible.length} cửa hàng</span></div>
    {visible.length ? <div className="mk-shop-grid">{visible.map(shop => <ShopCard key={shop.id} shop={shop} count={products.filter(p => p.shopId === shop.id).length} />)}</div> : <Empty title="Không tìm thấy cửa hàng" />}
  </>;
}

function ShopDetail({ shops, products }) {
  const { shopId } = useParams();
  const shop = shops.find(item => item.id === shopId);
  if (!shop) return <Missing to={base + '/shops'} />;
  const items = products.filter(product => product.shopId === shopId);
  return <><Link className="mk-back" to={base + '/shops'}>← Tất cả cửa hàng</Link>
    <div className="mk-detail-banner"><div className="mk-shop-symbol"><Store size={32} /></div>
      <div><span className="mk-eyebrow">CỬA HÀNG</span><h1>{shop.name}</h1><p>{shop.description}</p>
        <div className="mk-inline"><span><MapPin size={16} /> {shop.city}</span><span>{shop.email}</span><span>{items.length} sản phẩm</span></div>
      </div></div>
    <section className="mk-section"><SectionHeading title="Top 5 bán chạy" /><ProductGrid items={items.filter(product => product.bestseller).sort((a, b) => b.sold - a.sold)} shops={shops} /></section><section className="mk-section"><SectionHeading title="Các sản phẩm khác" /><ProductGrid items={items.filter(product => !product.bestseller)} shops={shops} /></section>
  </>;
}

function Catalog({ products, shops }) {
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState('');
  const [sort, setSort] = useState('');
  const visible = products.filter(product => (!category || product.category === category) && matches(query, product.name, product.description, product.category));
  if (sort) visible.sort((a, b) => sort === 'sold' ? (b.sold || 0) - (a.sold || 0) : sort === 'price-up' ? a.price - b.price : b.price - a.price);
  return <><PageHeading eyebrow="MARKETPLACE / DANH MỤC" title="Danh sách sản phẩm" detail="Tìm sản phẩm theo danh mục, từ khóa hoặc mức giá." />
    <div className="mk-filter-bar">
      <SearchField label="Tìm sản phẩm" query={query} setQuery={setQuery} />
      <select aria-label="Danh mục" value={category} onChange={event => setCategory(event.target.value)}><option value="">Mọi danh mục</option>{categories.map(item => <option key={item}>{item}</option>)}</select>
      <select aria-label="Sắp xếp" value={sort} onChange={event => setSort(event.target.value)}><option value="">Sắp xếp mặc định</option><option value="price-up">Giá tăng dần</option><option value="price-down">Giá giảm dần</option><option value="sold">Bán chạy nhất</option></select>
      <span>{visible.length} sản phẩm</span>
    </div><ProductGrid key={query + category + sort} items={visible} shops={shops} />
  </>;
}

function ReviewForm({ productId, onAdd }) {
  const [feedback, setFeedback] = useState('');
  async function submit(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const author = values.get('author').trim();
    const content = values.get('content').trim();
    if (author.length < 2 || content.length < 10) {
      setFeedback('Nhập tên từ 2 ký tự và đánh giá từ 10 ký tự.');
      return;
    }
    try { await onAdd({ productId, content, rating: Number(values.get('rating')) }); } catch (failure) { setFeedback(failure.message); return; }
    form.reset();
    setFeedback('Đã gửi đánh giá. Bình luận sẽ xuất hiện sau khi được duyệt trong khu quản trị.');
  }

  return <form className="mk-panel mk-form mk-review-form" onSubmit={submit}>
    <h2>Viết đánh giá</h2><p>Đánh giá sẽ hiển thị sau khi được duyệt.</p>
    <label>Tên hiển thị<input name="author" placeholder="Ví dụ: An Nguyễn" required minLength={2} maxLength={60} /></label>
    <label>Điểm đánh giá<select name="rating" required defaultValue="5">{[5, 4, 3, 2, 1].map(value => <option key={value} value={value}>{value} sao</option>)}</select></label>
    <label>Nội dung đánh giá<textarea name="content" placeholder="Chia sẻ trải nghiệm về sản phẩm" rows={4} required minLength={10} maxLength={1000} /></label>
    <button className="mk-button" type="submit">Gửi đánh giá <ArrowRight size={16} /></button>
    <span className="mk-feedback" role="status">{feedback}</span>
  </form>;
}

function ProductDetail({ products, shops, onAdd }) {
  const { productId } = useParams();
  const product = products.find(item => item.id === productId);
  const shop = shops.find(item => item.id === product?.shopId);
  const [productReviews, setProductReviews] = useState([]);
  const [reviewError, setReviewError] = useState('');
  useEffect(() => {
    let active = true;
    setProductReviews([]);
    readProductReviews(productId).then(rows => { if (active) setProductReviews(rows); }).catch(failure => { if (active) setReviewError(failure.message); });
    return () => { active = false; };
  }, [productId]);
  const visible = productReviews.filter(item => item.status === 'approved');
  const pager = usePagination(visible, 10);
  if (!product) return <Missing to={base + '/products'} />;
  const average = visible.length ? (visible.reduce((total, item) => total + item.rating, 0) / visible.length).toLocaleString('vi-VN', { maximumFractionDigits: 1 }) : null;
  return <><Link className="mk-back" to={base + '/products'}>← Tất cả sản phẩm</Link>
    <section className="mk-detail-grid"><ProductMedia key={product.id} product={product} />
      <div className="mk-detail-copy"><span className="mk-eyebrow">{product.category} / SẢN PHẨM</span><h1>{product.name}</h1>
        <Link className="mk-text-link" to={base + '/shops/' + shop.id}><Store size={17} /> {shop.name}</Link>
        {product.bestseller && <span className="mk-bestseller">Top bán chạy của cửa hàng</span>}<strong className="mk-price">{money(product.price)}</strong><p>Đã bán {(product.sold || 0).toLocaleString('vi-VN')} · {visible.length.toLocaleString('vi-VN')} bình luận</p><p>{product.description}</p>
        <div className="mk-inline"><span><Package size={17} /> {product.stock ? 'Còn ' + product.stock + ' trong kho' : 'Hết hàng'}</span>
          <span><MessageSquareText size={17} /> {average ? average + ' / 5 từ ' + visible.length + ' bình luận' : 'Chưa có bình luận'}</span></div>
        <Link className="mk-button mk-button-outline" to={verificationLink(product.id)}>Xác minh đánh giá <ArrowRight size={16} /></Link>
        <ReviewTrust product={product} reviews={productReviews}/>
      </div>
    </section>
    {reviewError && <p role="alert">{reviewError}</p>}<section className="mk-section mk-review-grid" id="reviews"><div><div className="mk-review-title-actions"><SectionHeading title="Bình luận sản phẩm" detail={visible.length + ' bình luận đã duyệt'} /><Link className="mk-button mk-button-outline mk-verify-button" to={verificationLink(product.id)}><ShieldCheck size={17}/> Xác minh đánh giá</Link></div>
      {visible.length ? <div className="mk-review-list">{pager.items.map(review => <article className="mk-panel mk-review" key={review.id}>
        <div className="mk-review-head"><div className="mk-avatar">{review.author.slice(0, 1)}</div><div><strong>{review.author}</strong><small>{review.date}</small></div><span className="mk-source">{sources[review.source]}</span></div>
        <span className="mk-stars" aria-label={review.rating + ' sao'}>{'★'.repeat(review.rating)}<span>{'☆'.repeat(5 - review.rating)}</span></span><p>{review.content}</p>
      </article>)}</div> : <Empty title="Chưa có bình luận đã duyệt" detail="Bạn có thể gửi đánh giá bằng biểu mẫu bên cạnh." />}
    <Pagination total={visible.length} page={pager.page} pageSize={10} onChange={pager.setPage} /></div><ReviewForm key={productId} productId={productId} onAdd={onAdd} /></section><section className="mk-section"><ReviewReader key={productId} product={product} reviews={productReviews} /></section>
  </>;
}

export default function Marketplace() {
  const [data, setData] = useState({ shops: [], products: [], reviews: [], users: [] });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const { user } = useAuth();
  const { pathname, hash } = useLocation();
  const isAdmin = pathname === admin || pathname.startsWith(admin + '/');
  async function refresh() {
    const result = await api.get('/api/marketplace/catalog', { management: isAdmin });
    setData(result);
    setError('');
  }
  useEffect(() => {
    let active = true;
    setLoading(true);
    api.get('/api/marketplace/catalog', { management: isAdmin }).then(result => {
      if (active) { setData(result); setError(''); }
    }).catch(failure => { if (active) setError(failure.message); }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [isAdmin, user?.id]);
  useEffect(() => {
    const anchor = hash === '#reviews' ? document.getElementById('reviews') : null;
    if (anchor) anchor.scrollIntoView();
    else window.scrollTo(0, 0);
  }, [pathname, hash]);
  const shops = data.shops.filter(item => item.status === 'active');
  const products = data.products.filter(item => item.status === 'active' && shops.some(shop => shop.id === item.shopId));
  const activeProductIds = new Set(products.map(product => product.id));
  const reviews = data.reviews.filter(item => item.status === 'approved' && activeProductIds.has(item.productId));

  if (loading) return <StoreShell isAdmin={isAdmin}><p role="status">Đang tải Marketplace từ API…</p></StoreShell>;
  if (error) return <StoreShell isAdmin={isAdmin}><p role="alert">{error}</p><button className="mk-button" onClick={() => refresh().catch(failure => setError(failure.message))}>Thử kết nối lại</button></StoreShell>;
  if (isAdmin && !user) return <StoreShell isAdmin={false}><Link to="/login" state={{ from: { pathname } }}>Đăng nhập để quản trị</Link></StoreShell>;
  if (isAdmin && !['admin', 'engineer', 'seller'].includes(user?.role)) return <StoreShell isAdmin={false}><p role="alert">Tài khoản chưa được cấp quyền quản trị.</p></StoreShell>;
  return <StoreShell isAdmin={isAdmin}><Routes>
    <Route index element={<Home shops={shops} products={products} reviews={reviews} reviewTotal={data.reviewTotal} />} />
    <Route path="shops" element={<ShopDirectory shops={shops} products={products} />} />
    <Route path="shops/:shopId" element={<ShopDetail shops={shops} products={products} />} />
    <Route path="products" element={<Catalog shops={shops} products={products} />} />
    <Route path="products/:productId" element={<ProductDetail products={products} shops={shops} reviews={data.reviews}
      onAdd={review => api.post('/api/marketplace/reviews', review)} />} />
    <Route path="admin/*" element={<MarketplaceAdmin data={data} refresh={refresh} />} />
    <Route path="*" element={<Missing />} />
  </Routes></StoreShell>;
}
