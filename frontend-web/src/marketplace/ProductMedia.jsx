import React, { useState } from 'react';
import { Image as ImageIcon, Play } from 'lucide-react';
import Artwork from './Artwork';

const categories = { 'Gia dụng':'home', 'Thời trang':'fashion', 'Làm đẹp':'beauty', 'Điện lạnh':'cooling' };

export default function ProductMedia({ product }) {
  const [selected, setSelected] = useState(0);
  const [error, setError] = useState('');
  const group = product.data_kind === 'synthetic' ? categories[product.category] : null;
  const media = [
    ...(product.image ? [{ type:'image', url:product.image, label:'Ảnh sản phẩm' }] : []),
    ...(group ? [1,2,3].map(index => ({type:'image', url:`/assets/product-demo/${group}-${index}.jpg`, label:`Ảnh minh họa ${index}`})) : []),
    ...(group ? [{type:'video',url:`/assets/product-demo/${group}.webm`,poster:`/assets/product-demo/${group}-1.jpg`,label:'Video minh họa'}] : []),
  ];
  const active = media[selected] || media[0];
  if (!active) return <Artwork variant={product.art} image={product.image} />;
  return <section className="mk-product-media" aria-label="Ảnh và video sản phẩm">
    <div className="mk-media-stage">
      {active.type === 'video' ? <video key={active.url} controls playsInline preload="metadata" poster={active.poster} onError={() => setError('Chưa phát được video. Bạn thử tải lại trang nhé.')} aria-label={`Video minh họa ngành ${product.category}`}><source src={active.url} type="video/webm" />Trình duyệt chưa hỗ trợ video WebM.</video>
        : <img key={active.url} src={active.url} alt={`${product.name} — ${active.label}`} onError={() => setError('Chưa tải được ảnh. Bạn thử chọn ảnh khác nhé.')} />}
      <span className="mk-media-badge">{active.type === 'video' ? <Play size={14} /> : <ImageIcon size={14} />}{active.type === 'video' ? 'Video' : 'Hình ảnh'}</span>
    </div>
    <div className="mk-media-thumbnails" aria-label="Chọn ảnh hoặc video">{media.map((item,index) => <button key={item.url} type="button" aria-label={item.label} aria-pressed={selected === index} onClick={() => { setSelected(index); setError(''); }}>
      <img src={item.poster || item.url} alt="" />{item.type === 'video' && <span className="mk-media-play"><Play size={18} fill="currentColor" /></span>}
    </button>)}</div>
    {group && <p className="mk-media-note">Ảnh và video minh họa ngành {product.category.toLocaleLowerCase('vi')}, không phải ảnh chụp thực tế của sản phẩm.</p>}
    {error && <p role="alert">{error}</p>}
  </section>;
}
