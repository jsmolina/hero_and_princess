// Read the real create() methods without Phaser, recording every named pose.
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

const root = resolve(process.argv[2]);
const constantsCode = readFileSync(resolve(root, 'src/scenes/constants.js'), 'utf8')
  .replace(/^export\s*\{.*\};?\s*$/gm, '');
const { ACTIONS, DEFAULT_HITS } = new Function(`${constantsCode}\nreturn { ACTIONS, DEFAULT_HITS };`)();
const utils = {
  addHeroTo: (art, actions) => ({ __pose: true, sheet: 'hero', scale: .25, rotate: 0, ...art, actions }),
  addOthers: (art, actions) => ({ __pose: true, sheet: 'others', scale: .25, rotate: 0, ...art, actions }),
};
const inventory = [];

function collect(value, path, source) {
  if (!value || typeof value !== 'object') return;
  if (value.__pose) {
    const { __pose, ...art } = value;
    inventory.push({ id: path.join('.'), source, ...art });
    return;
  }
  for (const [key, child] of Object.entries(value)) {
    collect(child, [...path, key.replace(/^_/, '')], source);
  }
}

for (const name of ['Hero', 'Enemies', 'Statics', 'Princess']) {
  const source = `src/scenes/objects/${name}.js`;
  const code = readFileSync(resolve(root, source), 'utf8')
    .replace(/^import\s.*$/gm, '')
    .replace(/^export default\s.*$/gm, '');
  const object = new Function('ACTIONS', 'DEFAULT_HITS', `${code}\nreturn new ${name}();`)(ACTIONS, DEFAULT_HITS);
  object.create(utils);
  if (name === 'Enemies' && process.argv[3] === '--enemy-fsm') {
    process.stdout.write(JSON.stringify({patrol: object._monkeyFsm2, fight: object._monkeyFightFsm2, hits: DEFAULT_HITS}, null, 2) + '\n');
    process.exit(0);
  }
  collect(object, [name.toLowerCase()], source);
}

process.stdout.write(JSON.stringify(inventory, null, 2) + '\n');
