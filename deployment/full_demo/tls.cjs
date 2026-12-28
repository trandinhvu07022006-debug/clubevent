// TLS is local only. The Windows certificate store remains untouched.
const tls = require('node:tls');
const net = require('node:net');
const fs = require('node:fs');
const qa = process.env.KMG_V7364_QA === '1';
tls.createServer({ key: fs.readFileSync('localhost.key'), cert: fs.readFileSync('localhost.crt'), minVersion: 'TLSv1.2' }, client => {
  const origin = net.connect(qa ? 19864 : 19837, '127.0.0.1');
  for (const [source, target] of [[client, origin], [origin, client]]) {
    source.on('error', () => target.destroy());
    source.on('close', () => target.destroy());
    source.setTimeout(60000, () => source.destroy());
    source.pipe(target);
  }
}).listen(qa ? 18464 : 18437, '127.0.0.1');

