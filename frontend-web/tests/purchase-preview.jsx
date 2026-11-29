import React,{useState} from 'react';
import {createRoot} from 'react-dom/client';
import PurchaseSupport from '../src/components/PurchaseSupport';
import cases from './fixtures/purchase-cases.json';
import '../src/pages/inspector.css';
function Preview(){const [key,setKey]=useState('synthetic_1000');return <main style={{maxWidth:960,margin:'24px auto',padding:20,fontFamily:'system-ui',color:'#17243d'}}><h1>Kiểm chứng giao diện hỗ trợ cân nhắc mua</h1><p>Trang kiểm thử component, không phải kết quả thu thập live mới.</p><div style={{display:'flex',gap:12,flexWrap:'wrap'}}><button onClick={()=>setKey('synthetic_1000')}>Synthetic 1.000</button><button onClick={()=>setKey('synthetic_10_of_2000')}>Synthetic 10/2.000</button><button onClick={()=>setKey('real_reader_5')}>JSON Lazada thật — 5 bản</button></div><PurchaseSupport result={cases[key]}/></main>}
createRoot(document.getElementById('root')).render(<Preview/>);