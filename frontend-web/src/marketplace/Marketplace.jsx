import React, { useEffect, useState } from 'react';
import { ArrowDownRight, ArrowRight, Boxes, ChartNoAxesColumn, Compass, LayoutDashboard, MapPin, MessageSquareText, Package, ShieldCheck, Store, Users } from 'lucide-react';
import { Link, NavLink, Route, Routes, useLocation, useParams } from 'react-router-dom';
import Artwork from './Artwork';
import MarketplaceAdmin from './MarketplaceAdmin';
import { categories, demoKey, loadDemo, money, sources } from './demo';
import { Empty, matches, Missing, PageHeading, SearchField } from './MarketplaceUi';
import './marketplace.css';

const base = '/marketplace';
const admin = base + '/admin';
const mainNav = [['Khám phá', base, Compass], ['Cửa hàng', base + '/shops', Store], ['Sản phẩm', base + '/products', Package]];
const adminNav = [
  ['Tổng quan', admin, LayoutDashboard], ['Cửa hàng', admin + '/shops', Store],
  ['Sản phẩm', admin + '/products', Package], ['Bình luận', admin + '/reviews', MessageSquareText],
  ['Người dùng', admin + '/users', Users], ['Vai trò', admin + '/roles', ShieldCheck],
  ['Phân tích review', admin + '/analysis', ChartNoAxesColumn],
];

function Navigation({ items }) {
  return items.map(([label, to, Icon]) => <NavLink key={to} to={to} end>
    <Icon size={17} aria-hidden="true" /> {label}
  </NavLink>);
}

function StoreShell({ children, isAdmin, storageError }) {
  return <div className="mk">
    <header className="mk-header">
      <div className="mk-header-inner">
        <Link to={base} className="mk-brand">
          <span className="mk-brand-mark"><Boxes size={22} aria-hidden="true" /></span>
          <span>FRD <strong>Market</strong></span>
        </Link>
        <nav className="mk-main-nav" aria-label="Marketplace"><Navigation items={mainNav} /></nav>
        <Link className="mk-button mk-button-outline" to={isAdmin ? base : admin}>{isAdmin ? 'Xem Marketplace' : 'Khu quản trị'} <ArrowRight size={16} /></Link>
      </div>
    </header>
    {storageError && <div className="mk-storage" role="alert">Bộ nhớ trình duyệt không khả dụng. Thay đổi chỉ được giữ trong phiên này.</div>}
    {isAdmin ? <div className="mk-admin-layout">
      <aside className="mk-sidebar"><span className="mk-eyebrow">KHÔNG GIAN QUẢN TRỊ</span><nav aria-label="Quản trị"><Navigation items={adminNav} /></nav></aside>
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
    <div><h3>{shop.name}</h3><p><MapPin size={14} /> {shop.city} · {count} sản phẩm</p></div>
    <ArrowRight size={18} className="mk-card-arrow" />
  </Link>;
}

function ProductCard({ product, shop }) {
  return <Link to={base + '/products/' + product.id} className="mk-product-card">
    <Artwork variant={product.art} image={product.image} />
    <div className="mk-card-info"><span className="mk-eyebrow">{product.category}</span><h3>{product.name}</h3>
      <p>{shop?.name}</p><div className="mk-card-bottom"><strong>{money(product.price)}</strong><ArrowRight size={18} /></div>
    </div>
  </Link>;
}

function ProductGrid({ items, shops }) {
  return items.length ? <div className="mk-product-grid">{items.map(product =>
    <ProductCard key={product.id} product={product} shop={shops.find(shop => shop.id === product.shopId)} />
  )}</div> : <Empty title="Không tìm thấy sản phẩm" detail="Thử thay đổi từ khóa hoặc bộ lọc." />;
}

function Home({ shops, products, reviews }) {
  return <>
    <section className="mk-hero">
      <div className="mk-hero-copy"><span className="mk-kicker"><span /> FRD MARKET</span>
        <h1>Khám phá sản phẩm.<br /><em>Hiểu rõ đánh giá.</em></h1>
        <p>Khám phá cửa hàng, xem sản phẩm và đọc bình luận có ghi rõ nguồn.</p>
        <div className="mk-actions"><Link className="mk-button mk-button-cream" to={base + '/products'}>Khám phá sản phẩm <ArrowRight size={17} /></Link>
          <Link className="mk-hero-link" to={base + '/shops'}>Xem cửa hàng <ArrowDownRight size={17} /></Link></div>
      </div>
      <div className="mk-hero-visual"><Artwork /><span><span>01 / SẢN PHẨM NỔI BẬT</span><strong>Airwave S1</strong></span></div>
    </section>
    <div className="mk-home-meta"><span><Store size={18} /> <strong>{shops.length}</strong> cửa hàng</span><span><Package size={18} /> <strong>{products.length}</strong> sản phẩm</span><span><MessageSquareText size={18} /> <strong>{reviews.length}</strong> bình luận hiển thị</span><span><ShieldCheck size={18} /> Nguồn đánh giá được gắn nhãn</span></div>
    <section className="mk-section"><SectionHeading title="Sản phẩm nổi bật" detail="Khám phá sản phẩm từ các cửa hàng trên FRD Market." to={base + '/products'} link="Tất cả sản phẩm" /><ProductGrid items={products.slice(0, 3)} shops={shops} /></section>
    <section className="mk-section"><SectionHeading title="Khám phá cửa hàng" to={base + '/shops'} link="Tất cả cửa hàng" />
      <div className="mk-shop-grid">{shops.slice(0, 3).map(shop => <ShopCard key={shop.id} shop={shop} count={products.filter(p => p.shopId === shop.id).length} />)}</div>
      {!shops.length && <Empty title="Chưa có cửa hàng đang hoạt động" />}
    </section>
  </>;
}

function ShopDirectory({ shops, products }) {
  const [query, setQuery] = useState('');
  const visible = shops.filter(shop => matches(query, shop.name, shop.city, shop.description));
  return <><PageHeading eyebrow="MARKETPLACE / CỬA HÀNG" title="Danh sách cửa hàng" detail="Tìm cửa hàng và xem danh mục sản phẩm của từng shop." />
    <div className="mk-filter-bar"><SearchField label="Tìm cửa hàng" query={query} setQuery={setQuery} /><span>{visible.length} cửa hàng</span></div>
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
    <section className="mk-section"><SectionHeading title="Sản phẩm của cửa hàng" /><ProductGrid items={items} shops={shops} /></section>
  </>;
}

function Catalog({ products, shops }) {
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState('');
  const [sort, setSort] = useState('');
  const visible = products.filter(product => (!category || product.category === category) && matches(query, product.name, product.description, product.category));
  if (sort) visible.sort((a, b) => sort === 'price-up' ? a.price - b.price : b.price - a.price);
  return <><PageHeading eyebrow="MARKETPLACE / DANH MỤC" title="Danh sách sản phẩm" detail="Tìm sản phẩm theo danh mục, từ khóa hoặc mức giá." />
    <div className="mk-filter-bar">
      <SearchField label="Tìm sản phẩm" query={query} setQuery={setQuery} />
      <select aria-label="Danh mục" value={category} onChange={event => setCategory(event.target.value)}><option value="">Mọi danh mục</option>{categories.map(item => <option key={item}>{item}</option>)}</select>
      <select aria-label="Sắp xếp" value={sort} onChange={event => setSort(event.target.value)}><option value="">Sắp xếp mặc định</option><option value="price-up">Giá tăng dần</option><option value="price-down">Giá giảm dần</option></select>
      <span>{visible.length} sản phẩm</span>
    </div><ProductGrid items={visible} shops={shops} />
  </>;
}

function ReviewForm({ productId, onAdd }) {
  const [feedback, setFeedback] = useState('');
  function submit(event) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    const author = values.get('author').trim();
    const content = values.get('content').trim();
    if (author.length < 2 || content.length < 10) {
      setFeedback('Nhập tên từ 2 ký tự và đánh giá từ 10 ký tự.');
      return;
    }
    onAdd({ id: crypto.randomUUID(), productId, author, content, rating: Number(values.get('rating')), source: 'internal_demo', status: 'pending', date: new Date().toLocaleDateString('sv-SE') });
    event.currentTarget.reset();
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

function ProductDetail({ products, shops, reviews, onAdd }) {
  const { productId } = useParams();
  const product = products.find(item => item.id === productId);
  if (!product) return <Missing to={base + '/products'} />;
  const shop = shops.find(item => item.id === product.shopId);
  const visible = reviews.filter(item => item.productId === productId && item.status === 'approved');
  const average = visible.length ? (visible.reduce((total, item) => total + item.rating, 0) / visible.length).toLocaleString('vi-VN', { maximumFractionDigits: 1 }) : null;
  return <><Link className="mk-back" to={base + '/products'}>← Tất cả sản phẩm</Link>
    <section className="mk-detail-grid"><Artwork variant={product.art} image={product.image} />
      <div className="mk-detail-copy"><span className="mk-eyebrow">{product.category} / SẢN PHẨM</span><h1>{product.name}</h1>
        <Link className="mk-text-link" to={base + '/shops/' + shop.id}><Store size={17} /> {shop.name}</Link>
        <strong className="mk-price">{money(product.price)}</strong><p>{product.description}</p>
        <div className="mk-inline"><span><Package size={17} /> {product.stock ? 'Còn ' + product.stock + ' trong kho' : 'Hết hàng'}</span>
          <span><MessageSquareText size={17} /> {average ? average + ' / 5 từ ' + visible.length + ' bình luận' : 'Chưa có bình luận'}</span></div>
        <Link className="mk-button mk-button-outline" to={admin + '/analysis?product=' + encodeURIComponent(product.id)}>Xem màn hình phân tích <ArrowRight size={16} /></Link>
      </div>
    </section>
    <section className="mk-section mk-review-grid" id="reviews"><div><SectionHeading title="Bình luận sản phẩm" detail={visible.length + ' bình luận đã duyệt'} />
      {visible.length ? <div className="mk-review-list">{visible.map(review => <article className="mk-panel mk-review" key={review.id}>
        <div className="mk-review-head"><div className="mk-avatar">{review.author.slice(0, 1)}</div><div><strong>{review.author}</strong><small>{review.date}</small></div><span className="mk-source">{sources[review.source]}</span></div>
        <span className="mk-stars" aria-label={review.rating + ' sao'}>{'★'.repeat(review.rating)}<span>{'☆'.repeat(5 - review.rating)}</span></span><p>{review.content}</p>
      </article>)}</div> : <Empty title="Chưa có bình luận đã duyệt" detail="Bạn có thể gửi đánh giá bằng biểu mẫu bên cạnh." />}
    </div><ReviewForm key={productId} productId={productId} onAdd={onAdd} /></section>
  </>;
}

export default function Marketplace() {
  const [data, setData] = useState(loadDemo);
  const [storageError, setStorageError] = useState(false);
  const { pathname, hash } = useLocation();
  const isAdmin = pathname === admin || pathname.startsWith(admin + '/');
  useEffect(() => {
    try { localStorage.setItem(demoKey, JSON.stringify(data)); setStorageError(false); }
    catch { setStorageError(true); }
  }, [data]);
  useEffect(() => {
    const anchor = hash === '#reviews' ? document.getElementById('reviews') : null;
    if (anchor) anchor.scrollIntoView();
    else window.scrollTo(0, 0);
  }, [pathname, hash]);
  const shops = data.shops.filter(item => item.status === 'active');
  const products = data.products.filter(item => item.status === 'active' && shops.some(shop => shop.id === item.shopId));
  const reviews = data.reviews.filter(item => item.status === 'approved' && products.some(product => product.id === item.productId));

  return <StoreShell isAdmin={isAdmin} storageError={storageError}><Routes>
    <Route index element={<Home shops={shops} products={products} reviews={reviews} />} />
    <Route path="shops" element={<ShopDirectory shops={shops} products={products} />} />
    <Route path="shops/:shopId" element={<ShopDetail shops={shops} products={products} />} />
    <Route path="products" element={<Catalog shops={shops} products={products} />} />
    <Route path="products/:productId" element={<ProductDetail products={products} shops={shops} reviews={data.reviews}
      onAdd={review => setData(current => ({ ...current, reviews: [review, ...current.reviews] }))} />} />
    <Route path="admin/*" element={<MarketplaceAdmin data={data} setData={setData} />} />
    <Route path="*" element={<Missing />} />
  </Routes></StoreShell>;
}
