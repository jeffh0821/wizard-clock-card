// Build the JFH-named ES module from the tested source.
// The only change is the explicit CARDNAME declaration, so both this fork's
// module and the community card can load in the same dashboard.
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');

const root = path.join(__dirname, '..');
const source = fs.readFileSync(path.join(root, 'wizard-clock-card.js'));
const original = Buffer.from('const CARDNAME = "wizard-clock-card";');
const replacement = Buffer.from('const CARDNAME = "wizard-clock-card-jfh";');

const first = source.indexOf(original);
if (first < 0 || source.indexOf(original, first + original.length) !== -1) {
  throw new Error('Expected exactly one explicit upstream CARDNAME declaration');
}

const output = Buffer.concat([
  source.subarray(0, first),
  replacement,
  source.subarray(first + original.length)
]);

const destination = path.join(root, 'wizard-clock-card-jfh.js');
const temporary = path.join(root, `.wizard-clock-card-jfh.${process.pid}.tmp`);
try {
  fs.writeFileSync(temporary, output, {flag: 'wx'});
  fs.renameSync(temporary, destination);
} finally {
  if (fs.existsSync(temporary)) fs.unlinkSync(temporary);
}
console.log(`${crypto.createHash('sha256').update(output).digest('hex')}  ${destination}`);
