"""Assemble docs/index.html from head.html + body.html + engine2.js."""
h = (open('head.html').read() + open('body.html').read()).replace('/*ENGINE*/', open('engine2.js').read())
open('../docs/index.html', 'w').write(h)
print('wrote ../docs/index.html')
