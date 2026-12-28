// TLS is local only. The Windows certificate store remains untouched.
const tls = require('node:tls');
const net = require('node:net');
const fs = require('node:fs');
tls.createServer({ key: fs.readFileSync('localhost.key'), cert: fs.readFileSync('localhost.crt'), minVersion: 'TLSv1.2' }, client => {
  const origin = net.connect(19863, '127.0.0.1');
  for (const [source, target] of [[client, origin], [origin, client]]) {
    source.on('error', () => target.destroy());
    source.on('close', () => target.destroy());
    source.setTimeout(60000, () => source.destroy());
    source.pipe(target);
  }
}).listen(18463, '127.0.0.1');

