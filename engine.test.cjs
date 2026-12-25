const test = require('node:test')
const assert = require('node:assert/strict')
const evaluate = require('./docs/engine')
function scan(delta,volume=250,balance=10000) {
  return evaluate([
    {name:'Binance',ask:60000,bid:59999,volume,fee:.001},
    {name:'Coinbase',ask:60001+delta,bid:60000+delta,volume:250,fee:.005}
  ],.01,5,balance)
}
test('fees, slippage and paper settlement',()=>{
  const result=scan(1000)
  assert.equal(result.net,5.75)
  assert.equal(result.balance,10005.75)
  assert.equal(result.reason,'')
})
test('reject unprofitable, illiquid and unfunded scans',()=>{
  assert.equal(scan(500).reason,'Below threshold')
  assert.equal(scan(1500,99).reason,'Low volume')
  assert.equal(scan(1500,100,20).reason,'Low balance')
  assert.equal(scan(1500,99).balance,10000)
})
test('reverse the route when Binance has the higher bid',()=>{
  assert.equal(scan(-1300).buy,'Coinbase')
})
test('reject missing prices',()=>assert.throws(()=>scan(NaN)))
