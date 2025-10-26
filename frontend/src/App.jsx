import React, { useEffect, useState } from 'react';
import axios from 'axios';

export default function App(){
  const [health, setHealth] = useState(null);
  useEffect(() => {
    axios.get('/api/')            // nginx proxies /api/ -> api container
      .then(r => setHealth(r.data))
      .catch(e => setHealth({ error: String(e) }));
  }, []);
  return (
    <div className="app">
      <header>
        <h1>AI Document Transformer</h1>
        <p className="tag">Upload, RAG, Generate, Transform — demo frontend</p>
      </header>

      <section className="card">
        <h2>Backend health</h2>
        <pre>{JSON.stringify(health, null, 2)}</pre>
      </section>

      <section className="features card">
        <h2>Quick Actions</h2>
        <ul>
          <li>Upload docs</li>
          <li>View RAG</li>
          <li>Generate content</li>
        </ul>
      </section>
    </div>
  );
}
