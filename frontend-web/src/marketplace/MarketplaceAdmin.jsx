import React, { useEffect, useRef, useState } from 'react';
import { ArrowRight, ChartNoAxesColumn, Check, EyeOff, MessageSquareText, Package, Pencil, Plus, ShieldCheck, Store, Trash2, Users, X } from 'lucide-react';
import { Link, Route, Routes } from 'react-router-dom';
import { categories, illustrations, labels, money, roles, sources } from './marketConfig';
import { Empty, matches, Missing, PageHeading, SearchField, Status } from './MarketplaceUi';
import Analysis from './Analysis';
import ReviewerAudit from './ReviewerAudit';
import AdminShopName from './AdminShopName';
import { useAuth } from '../contexts/AuthContext';
import { api } from '../lib/api';
import { marketRoot, saveEntity } from './marketApi';
import { Pagination, usePagination } from './Pagination';

const root = '/marketplace/admin';
const statusOptions = { active: labels.active, inactive: labels.inactive };
const reviewStatuses = { pending: labels.pending, approved: labels.approved, rejected: labels.rejected };
const roleOptions = Object.fromEntries(Object.keys(roles).map(role => [role, role]));
const optionList = items => Object.fromEntries(items.map(item => [item.id, item.name]));
const field = (name, label, options = {}) => ({ name, label, ...options });
const text = (name, label, maxLength) => field(name, label, { maxLength, minLength: 2 });
const select = (name, label, options) => field(name, label, { options });
const statusField = select('status', 'Trạng thái', statusOptions);
const emailField = field('email', 'Email', { type: 'email', maxLength: 160 });
const reviewContent = field('content', 'Nội dung', { type: 'textarea', minLength: 10, maxLength: 1000 });

const sections = {
  shops: {
    title: 'Quản lý cửa hàng', noun: 'cửa hàng', description: 'Tạo cửa hàng, gán chủ sở hữu và quản lý trạng thái hiển thị.',
    defaults: { status: 'active' },
    fields: data => [
      text('name', 'Tên cửa hàng', 80), select('category', 'Ngành hàng', Object.fromEntries(categories.map(item => [item, item]))), text('city', 'Tỉnh / thành phố', 80), emailField,
      select('ownerId', 'Chủ sở hữu', optionList(data.users.filter(user => user.role === 'SHOP_OWNER' && user.status === 'active'))),
      statusField, field('description', 'Mô tả cửa hàng', { type: 'textarea', minLength: 5, maxLength: 500 }),
    ],
    columns: [
      ['Cửa hàng', (shop, data) => <AdminShopName shop={shop} generation={data} />],
      ['Địa điểm', shop => shop.city], ['Chủ sở hữu', (shop, data) => data.users.find(user => user.id === shop.ownerId)?.name || 'Chưa gán'],
      ['Sản phẩm', (shop, data) => data.products.filter(item => item.shopId === shop.id).length],
      ['Trạng thái', shop => <Status value={shop.status} />],
    ],
  },
  products: {
    title: 'Quản lý sản phẩm', noun: 'sản phẩm', description: 'Quản lý danh mục, giá, tồn kho và cửa hàng sở hữu.',
    defaults: { status: 'active', category: categories[0], art: 'headphones', stock: 0, price: 0 },
    fields: data => [
      text('name', 'Tên sản phẩm', 100), select('shopId', 'Cửa hàng', optionList(data.shops)),
      select('category', 'Danh mục', Object.fromEntries(categories.map(item => [item, item]))),
      field('price', 'Giá bán (VND)', { type: 'number', min: 0, max: 1000000000 }),
      field('stock', 'Tồn kho', { type: 'number', min: 0, max: 1000000 }),
      select('art', 'Ảnh minh họa mặc định', illustrations), statusField,
      field('image', 'Địa chỉ ảnh HTTPS (tùy chọn)', { type: 'url', optional: true, maxLength: 1500 }),
      field('description', 'Mô tả sản phẩm', { type: 'textarea', minLength: 5, maxLength: 700 }),
    ],
    columns: [
      ['Sản phẩm', product => <><strong>{product.name}</strong><small>{product.category}</small></>],
      ['Cửa hàng', (product, data) => data.shops.find(shop => shop.id === product.shopId)?.name || '—'],
      ['Đã bán', product => (product.sold || 0).toLocaleString('vi-VN')], ['Giá', product => money(product.price)], ['Tồn kho', product => product.stock],
      ['Trạng thái', product => <Status value={product.status} />],
    ],
  },
  reviews: {
    title: 'Quản lý bình luận', noun: 'bình luận', description: 'Duyệt, ẩn và quản lý bình luận theo sản phẩm và nguồn dữ liệu.',
    defaults: { rating: 5, status: 'pending' },
    fields: data => [
      select('productId', 'Sản phẩm', optionList(data.products)), text('author', 'Tên hiển thị', 60),
      select('rating', 'Điểm đánh giá', Object.fromEntries([1, 2, 3, 4, 5].map(value => [value, value + ' sao']))),
      select('status', 'Trạng thái kiểm duyệt', reviewStatuses), reviewContent,
    ],
    columns: [
      ['Bình luận', review => <><strong>{review.author}</strong><small>{review.content}</small></>],
      ['Sản phẩm', (review, data) => data.products.find(product => product.id === review.productId)?.name || '—'],
      ['Điểm', review => <span className="mk-stars">{review.rating} ★</span>],
      ['Nguồn', review => <span className="mk-source">{sources[review.source]}</span>],
      ['Trạng thái', review => <Status value={review.status} />],
    ],
  },
  users: {
    title: 'Quản lý người dùng', noun: 'người dùng', description: 'Quản lý hồ sơ, gán vai trò và đặt trạng thái tài khoản.',
    defaults: { status: 'active', role: 'CUSTOMER' },
    fields: () => [text('name', 'Họ và tên', 80), emailField, select('role', 'Vai trò', roleOptions), statusField, field('password', 'Mật khẩu (tài khoản mới cần ít nhất 8 ký tự)', { type: 'password', optional: true, minLength: 8, maxLength: 128 })],
    columns: [
      ['Người dùng', user => <><strong>{user.name}</strong><small>{user.email}</small></>],
      ['Vai trò', user => <><code>{user.role}</code><small>{user.role === 'SUPER_ADMIN' ? 'Cấp 1 · Toàn quyền' : user.role === 'CUSTOMER' ? 'Khách hàng' : 'Cấp 2 · Quyền được giao'}</small></>], ['Trạng thái', user => <Status value={user.status} />],
    ],
  },
};

function Modal({ title, children, onClose }) {
  const dialog = useRef(null);
  useEffect(() => {
    const element = dialog.current;
    element.showModal();
    return () => element.close();
  }, []);
  return <dialog ref={dialog} className="mk-dialog" aria-labelledby="mk-dialog-title" onCancel={event => { event.preventDefault(); onClose(); }}>
    <div className="mk-dialog-head"><h2 id="mk-dialog-title">{title}</h2><button type="button" className="mk-icon-button" aria-label="Đóng" onClick={onClose}><X size={20} /></button></div>
    {children}
  </dialog>;
}

function EditForm({ section, config, item, data, onClose, onSave }) {
  const [error, setError] = useState('');
  const fields = config.fields(data);
  async function submit(event) {
    event.preventDefault();
    const raw = new FormData(event.currentTarget);
    const values = Object.fromEntries(fields.map(definition => {
      const value = raw.get(definition.name).trim();
      return [definition.name, definition.type === 'number' || definition.name === 'rating' ? Number(value) : value];
    }));
    const short = fields.find(definition => definition.minLength && !(definition.optional && !values[definition.name]) && values[definition.name].length < definition.minLength);
    if (short) return setError(short.label + ' cần ít nhất ' + short.minLength + ' ký tự.');
    if (values.image && !values.image.startsWith('https://')) return setError('Địa chỉ ảnh phải bắt đầu bằng https://.');
    if (values.email) {
      values.email = values.email.toLowerCase();
      if (data[section].some(row => row.id !== item?.id && row.email.toLowerCase() === values.email)) return setError('Email này đã được dùng.');
    }
    if (section === 'users' && data.shops.some(shop => shop.ownerId === item?.id) && (values.role !== 'SHOP_OWNER' || values.status !== 'active')) {
      return setError('Hãy chuyển quyền sở hữu các cửa hàng của tài khoản này trước khi đổi vai trò hoặc tạm ẩn.');
    }
    try { await onSave({
      id: item?.id || crypto.randomUUID(), ...item, ...values,
      ...(section === 'reviews' && { source: 'internal_demo', data_kind: item?.data_kind || 'user_supplied_unverified', date: item?.date ?? new Date().toLocaleDateString('sv-SE') }),
    }); } catch (failure) { setError(failure.message); }
  }
  return <Modal title={(item ? 'Chỉnh sửa ' : 'Thêm ') + config.noun} onClose={onClose}>
    <form className="mk-form mk-dialog-form" onSubmit={submit}>
      {section === 'reviews' && <p className="mk-field-hint">Nguồn bình luận: {sources.internal_demo}</p>}
      <div className="mk-fields">{fields.map(({ name, label, options, optional, type, ...limits }) => {
        const defaultValue = item?.[name] ?? config.defaults[name] ?? '';
        return <label key={name} className={type === 'textarea' ? 'mk-wide-field' : ''}>{label}
          {options ? <select name={name} defaultValue={defaultValue} required={!optional}>
            <option value="" disabled>{Object.keys(options).length ? 'Chọn ' + label.toLocaleLowerCase('vi') : 'Chưa có lựa chọn'}</option>
            {Object.entries(options).map(([value, title]) => <option key={value} value={value}>{title}</option>)}
          </select> : type === 'textarea' ? <textarea name={name} rows={3} defaultValue={defaultValue} required={!optional} {...limits} />
            : <input name={name} type={type || 'text'} defaultValue={defaultValue} required={!optional} {...limits} />}
        </label>;
      })}</div>
      {error && <p className="mk-error" role="alert">{error}</p>}
      <div className="mk-dialog-actions"><button type="button" className="mk-button mk-button-outline" onClick={onClose}>Hủy</button><button className="mk-button" type="submit">Lưu thay đổi</button></div>
    </form>
  </Modal>;
}

function deleteReason(section, row, data) {
  if (section === 'shops' && data.products.some(item => item.shopId === row.id)) return 'Hãy chuyển hoặc xóa các sản phẩm của cửa hàng trước.';
  if (section === 'products' && data.reviews.some(item => item.productId === row.id)) return 'Sản phẩm còn bình luận. Có thể chuyển sản phẩm sang trạng thái Tạm ẩn để giữ bình luận.';
  if (section === 'users' && data.shops.some(item => item.ownerId === row.id)) return 'Hãy chuyển quyền sở hữu các cửa hàng của tài khoản này trước.';
  return '';
}

function EntityPage({ section, data, refresh }) {
  const config = sections[section];
  const [query, setQuery] = useState('');
  const [filter, setFilter] = useState('');
  const [modal, setModal] = useState(null);
  const [notice, setNotice] = useState('');
  const isReviews = section === 'reviews';
  const [productFilter, setProductFilter] = useState('');
  const [serverReviews, setServerReviews] = useState({ items: [], total: 0 });
  const [serverPage, setServerPage] = useState(1);
  const [revision, setRevision] = useState(0);
  const [apiError, setApiError] = useState('');
  useEffect(() => {
    if (!isReviews) return;
    let active = true;
    const timer = setTimeout(() => {
      api.get(marketRoot + '/reviews', { management: true, page: serverPage, page_size: 20, q: query, status: filter || undefined, product_id: productFilter || undefined })
        .then(result => { if (active) { setServerReviews(result); setApiError(''); } })
        .catch(failure => { if (active) setApiError(failure.message); });
    }, 200);
    return () => { active = false; clearTimeout(timer); };
  }, [section, query, filter, productFilter, serverPage, revision]);
  const shopNames = new Map(data.shops.map(shop => [shop.id, shop.name]));
  const productNames = new Map(data.products.map(product => [product.id, product.name]));
  const visible = data[section].filter(item => (!filter || item.status === filter) && (!productFilter || item.productId === productFilter) &&
    (!query.trim() || matches(query, ...Object.values(item), shopNames.get(item.shopId), productNames.get(item.productId))));
  const pager = usePagination(visible, 20);
  const close = () => setModal(null);

  async function save(item, message) {
    try {
      const original = (isReviews ? serverReviews.items : data[section]).find(row => row.id === item.id);
      if (isReviews && original && original.content === item.content && original.rating === item.rating) {
        await api.patch(marketRoot + '/reviews/' + item.id, { status: item.status });
      } else {
        await saveEntity(section, item, Boolean(original));
      }
      await refresh();
      setRevision(value => value + 1);
      setNotice(message);
      close();
    } catch (failure) {
      setApiError(failure.message);
      throw failure;
    }
  }

  async function remove(item) {
    try {
      await api.delete(marketRoot + '/' + section + '/' + item.id);
      await refresh();
      setRevision(value => value + 1);
      setNotice('Đã cập nhật dữ liệu.');
      close();
    } catch (failure) { setApiError(failure.message); }
  }
  return <><PageHeading eyebrow="MARKETPLACE / QUẢN TRỊ" title={config.title} detail={config.description}
    action={<button className="mk-button" onClick={() => setModal({ type: 'edit' })}><Plus size={18} /> Thêm {config.noun}</button>} />
    {apiError && <p className="mk-error" role="alert">{apiError}</p>}
    <div className="mk-panel mk-table-panel">
      <div className="mk-filter-bar"><SearchField label={'Tìm ' + config.noun} query={query} setQuery={value => { setQuery(value); pager.setPage(1); setServerPage(1); }} />
        <select aria-label="Lọc theo trạng thái" value={filter} onChange={event => { setFilter(event.target.value); pager.setPage(1); setServerPage(1); }}><option value="">Mọi trạng thái</option>
          {Object.entries(isReviews ? reviewStatuses : statusOptions).map(([key, title]) => <option key={key} value={key}>{title}</option>)}
        </select>{isReviews && <select aria-label="Lọc sản phẩm bình luận" value={productFilter} onChange={event => { setProductFilter(event.target.value); pager.setPage(1); setServerPage(1); }}><option value="">Mọi sản phẩm</option>{data.products.map(product => <option key={product.id} value={product.id}>{product.name}</option>)}</select>}<span>{(isReviews ? serverReviews.total : visible.length).toLocaleString('vi-VN')} mục</span>
      </div>
      {notice && <p className="mk-table-notice" role="status">{notice}</p>}
      {(isReviews ? serverReviews.total : visible.length) ? <div className="mk-table-scroll" role="region" aria-label={config.title} tabIndex={0}><table>
        <thead><tr>{config.columns.map(([name]) => <th scope="col" key={name}>{name}</th>)}<th scope="col">Thao tác</th></tr></thead>
        <tbody>{(isReviews ? serverReviews.items : pager.items).map(item => {
          const internal = !isReviews || item.source === 'internal_demo';
          return <tr key={item.id}>{config.columns.map(([name, render]) => <td key={name}>{render(item, data)}</td>)}<td>
            <div className="mk-row-actions">
              {isReviews && item.status !== 'approved' && <button className="mk-icon-button" title="Duyệt bình luận" aria-label={'Duyệt bình luận của ' + item.author} onClick={() => save({ ...item, status: 'approved' }, 'Đã duyệt bình luận.').catch(() => {}) }><Check size={17} /></button>}
              {isReviews && item.status !== 'rejected' && <button className="mk-icon-button" title="Ẩn bình luận" aria-label={'Ẩn bình luận của ' + item.author} onClick={() => save({ ...item, status: 'rejected' }, 'Đã ẩn bình luận.').catch(() => {}) }><EyeOff size={17} /></button>}
              {internal && <><button className="mk-icon-button" title="Chỉnh sửa" aria-label={'Chỉnh sửa ' + (item.name || item.author)} onClick={() => setModal({ type: 'edit', item })}><Pencil size={16} /></button>
                <button className="mk-icon-button mk-delete" title="Xóa" aria-label={'Xóa ' + (item.name || item.author)} onClick={() => setModal({ type: 'delete', item })}><Trash2 size={16} /></button></>}
            </div>
          </td></tr>;
        })}</tbody>
      </table></div> : <Empty title="Không tìm thấy dữ liệu" detail="Thử đổi bộ lọc hoặc thêm một mục mới." />}
    </div>
    <Pagination total={isReviews ? serverReviews.total : visible.length} page={isReviews ? serverPage : pager.page} pageSize={20} onChange={isReviews ? setServerPage : pager.setPage} />
    {modal?.type === 'edit' && <EditForm section={section} config={config} item={modal.item} data={data} onClose={close}
      onSave={item => save(item, modal.item ? 'Đã lưu thay đổi.' : 'Đã thêm ' + config.noun + '.')} />}
    {modal?.type === 'delete' && <Modal title={'Xóa ' + config.noun + '?'} onClose={close}>
      <div className="mk-dialog-form"><p>{deleteReason(section, modal.item, data) || ('Mục “' + (modal.item.name || modal.item.author) + '” sẽ bị xóa khỏi dữ liệu trong trình duyệt.')}</p>
        <div className="mk-dialog-actions"><button className="mk-button mk-button-outline" onClick={close}>Quay lại</button>
          {!deleteReason(section, modal.item, data) && <button className="mk-button mk-button-danger" onClick={() => remove(modal.item)}>Xác nhận xóa</button>}
        </div>
      </div>
    </Modal>}
  </>;
}

function Overview({ data }) {
  const [pending, setPending] = useState([]);
  useEffect(() => {
    let active = true;
    api.get(marketRoot + '/reviews', { management: true, status: 'pending', page_size: 5 })
      .then(result => { if (active) setPending(result.items); }).catch(() => {});
    return () => { active = false; };
  }, [data.pendingTotal]);
  const metrics = [
    ['Cửa hàng', data.shops.length, Store, 'shops'], ['Sản phẩm', data.products.length, Package, 'products'],
    ['Bình luận', data.reviewTotal ?? data.reviews.length, MessageSquareText, 'reviews'], ['Người dùng', data.users.length, Users, 'users'],
  ];
  return <><PageHeading eyebrow="MARKETPLACE / TỔNG QUAN" title="Dashboard quản trị" detail="Theo dõi danh mục, tài khoản và các bình luận cần kiểm duyệt."
    action={<Link className="mk-button" to={root + '/analysis'}><ChartNoAxesColumn size={17} /> Phân tích review</Link>} />
    <div className="mk-metric-grid">{metrics.map(([name, count, Icon, to]) => <Link className="mk-panel mk-metric" to={root + '/' + to} key={to}><Icon size={21} /><span>{name}</span><strong>{count}</strong><small>Mở quản lý <ArrowRight size={13} /></small></Link>)}</div>
    <div className="mk-dashboard-grid"><section className="mk-panel mk-dashboard-panel"><div className="mk-section-heading"><div><h2>Chờ kiểm duyệt</h2><p>{data.pendingTotal ?? pending.length} bình luận đang chờ xử lý</p></div></div>
      {pending.length ? <ul className="mk-dashboard-list">{pending.slice(0, 5).map(item => <li key={item.id}><div className="mk-avatar">{item.author.slice(0, 1)}</div><div><strong>{item.author}</strong><p>{item.content}</p></div><Status value={item.status} /></li>)}</ul>
        : <Empty title="Hàng chờ đã trống" />}
      <Link className="mk-text-link" to={root + '/reviews'}>Mở quản lý bình luận <ArrowRight size={16} /></Link>
    </section><section className="mk-panel mk-dashboard-panel mk-security"><ShieldCheck size={29} /><h2>Vai trò và phân quyền</h2><p>Admin cấp 1 có toàn quyền. Cấp 2 chỉ thao tác trong vai trò được cấp.</p><Link className="mk-text-link" to={root + '/roles'}>Xem ma trận quyền <ArrowRight size={16} /></Link></section></div>
  </>;
}

const permissionRows = [
  ['Quản lý mọi cửa hàng', ['SUPER_ADMIN']],
  ['Quản lý shop và sản phẩm được giao', ['SUPER_ADMIN', 'SHOP_OWNER']],
  ['Kiểm duyệt bình luận', ['SUPER_ADMIN', 'MODERATOR']],
  ['Quản lý tài khoản và vai trò', ['SUPER_ADMIN']],
  ['Xem phân tích theo phạm vi được cấp', ['SUPER_ADMIN', 'SHOP_OWNER', 'MODERATOR']],
  ['Xem sản phẩm và gửi đánh giá', Object.keys(roles)],
];

function Permissions({ users }) {
  const {user} = useAuth();
  return <><PageHeading eyebrow="QUẢN TRỊ / PHÂN QUYỀN" title="Vai trò và quyền hạn" detail="Vai trò được ánh xạ từ tài khoản hiện có và kiểm tra ở Backend API."
    action={user?.role === 'admin' && <Link className="mk-button" to={root + '/users'}>Gán vai trò cho người dùng <ArrowRight size={16} /></Link>} />
    <div className="mk-metric-grid">{Object.entries(roles).map(([key, detail]) => <div className="mk-panel mk-role" key={key}><ShieldCheck size={20} /><code>{key}</code><strong>{key === 'SUPER_ADMIN' ? 'Cấp 1 · Quản trị cao nhất' : key === 'CUSTOMER' ? 'Khách hàng' : 'Cấp 2 · Quyền được giao'}</strong><p>{detail}</p><small>{users.filter(user => user.role === key).length} tài khoản</small></div>)}</div>
    <div className="mk-panel mk-table-scroll" role="region" aria-label="Ma trận quyền" tabIndex={0}><table><thead><tr><th scope="col">Quyền hệ thống</th>{Object.keys(roles).map(role => <th scope="col" key={role}>{role}</th>)}</tr></thead>
      <tbody>{permissionRows.map(([permission, assigned]) => <tr key={permission}><th scope="row">{permission}</th>{Object.keys(roles).map(role => <td key={role}>{assigned.includes(role) ? <span className="mk-granted"><Check size={16} /> Có</span> : '—'}</td>)}</tr>)}</tbody></table></div>
  </>;
}

export default function MarketplaceAdmin({ data, refresh }) {
  const { user } = useAuth();
  const allowed = user?.role === 'admin' ? Object.keys(sections) : user?.role === 'seller' ? ['shops','products'] : ['reviews'];
  return <Routes>
    <Route index element={<Overview data={data} />} />
    {allowed.map(section => <Route key={section} path={section} element={<EntityPage key={section} section={section} data={data} refresh={refresh} />} />)}
    <Route path="roles" element={<Permissions users={data.users} />} />
    <Route path="reviewers" element={<ReviewerAudit />} />
    <Route path="analysis" element={<Analysis data={data} />} />
    <Route path="*" element={<Missing to={root} />} />
  </Routes>;
}
