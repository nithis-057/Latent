// Browser counterpart to tools/{scout,analyst,executor}_tool.py.
function evaluateScan(quotes, size, threshold, balance) {
  for (const q of quotes) {
    if (![q.ask,q.bid,q.volume].every(Number.isFinite) ||
        q.ask < q.bid || q.bid <= 0 || q.volume < 0) throw Error('Invalid quote')
  }
  const [a,b] = quotes
  const [buy,sell] = a.bid > b.ask ? [b,a] : [a,b]
  const gap = sell.bid - buy.ask
  const costs = size * (buy.ask * buy.fee + sell.bid * sell.fee + .0005 * (buy.ask + sell.bid))
  const profit = gap * size - costs
  const reason = profit < threshold ? 'Below threshold' :
    Math.min(a.volume,b.volume) < 100 ? 'Low volume' :
    buy.ask * size * (1 + buy.fee + .0005) > balance ? 'Low balance' : ''
  const net = Math.round(profit * 100)/100
  return {buy:buy.name, sell:sell.name, gap, costs, net, reason,
    balance:reason ? balance : Math.round((balance+net)*100)/100}
}
if (typeof module !== 'undefined') module.exports = evaluateScan
