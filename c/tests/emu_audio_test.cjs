// Test the bundled emulator's actual ULA/mixer/fallback audio code without a browser.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const vm = require('node:vm');
const { execFileSync } = require('node:child_process');

const port = path.resolve(__dirname, '..');
const source = fs.readFileSync(path.join(port, 'emu/assets/index-CRUO-Ch-.js'), 'utf8');
const writePort = source.match(/writePort\(t\)\{this\.borderColor[^}]+\}/)?.[0];
const getAudio = source.match(/getAudioEarBit\(t\)\{[^}]+\}/)?.[0];
assert.ok(writePort && getAudio, 'ZX84 ULA methods not found; update the test after a bundle upgrade');
const ULA = vm.runInNewContext(`(class {
    constructor() { this.tapeActive=false; this.tapeEarBit=0; this.beeperBit=0; this.micBit=0; }
    ${writePort}
    ${getAudio}
})`);

function levels(writes) {
    const ula = new ULA();
    return writes.map(value => { ula.writePort(value); return ula.getAudioEarBit(false); });
}

// ROM BEEP leaves MIC high (bit 3) while toggling the speaker (bit 4).
assert.deepEqual(Array.from(levels([15,31,15,31])), [.1,1.1,.1,1.1]);
assert.deepEqual(Array.from(levels([0,16,0,16])), [0,1,0,1]); // Vicentin's actual port values.
assert.deepEqual(Array.from(levels([7,23,7,23])), [0,1,0,1]); // A white border changes no sound bits.
assert.deepEqual(Array.from(levels([0,8,0,8])), [0,.1,0,.1]); // Preserve MIC-only audio too.
const tape = new ULA();
tape.tapeActive=true;
tape.writePort(31);
assert.equal(tape.getAudioEarBit(true),0);
tape.tapeEarBit=1;
assert.equal(tape.getAudioEarBit(true),1);
console.log('ULA: speaker toggles with MIC held high or low; tape monitoring retained');

const mixerStart=source.indexOf('function Oc(s)');
const mixerEnd=source.indexOf('function Lg(s)',mixerStart);
assert.ok(mixerStart>=0 && mixerEnd>mixerStart);
const Mixer=vm.runInNewContext(source.slice(mixerStart,mixerEnd)+';qe');
const mixer=new Mixer(3500000);
mixer.init(48000);
const samples=[];
const sink={pushSample(left,right) { samples.push([left,right]); }};
for (const level of levels(Array.from({length:64},(_,i)=>i&1?31:15))) {
    mixer.accumulate(level,1709);
    mixer.generateSamples(sink,null,false);
}
assert.ok(samples.some(([left])=>left>.05) && samples.some(([left])=>left<-.05));
console.log('Mixer: ROM-style port writes produce an alternating, nonzero audio waveform');

// The deprecated ScriptProcessor fallback still delivers buffered PCM samples.
class AudioContext {
    constructor() { this.state='running'; this.sampleRate=48000; this.destination={}; }
    createGain() { return {gain:{value:1},connect(){}}; }
    createScriptProcessor(size) { return {bufferSize:size,connect(){}}; }
}
async function checkFallback() {
    const start=source.indexOf('const os=8192');
    const end=source.indexOf('const xf=2168',start);
    assert.ok(start>=0 && end>start);
    const Driver=vm.runInNewContext(source.slice(start,end)+';Ye',{AudioContext,SharedArrayBuffer:undefined});
    const driver=new Driver();
    await driver.init();
    driver.pushSample(.25,-.25);
    const channels=[new Float32Array(128),new Float32Array(128)];
    driver.audioCallback({outputBuffer:{getChannelData:index=>channels[index]}});
    assert.equal(channels[0][0],.25);
    assert.equal(channels[1][0],-.25);
    console.log('ScriptProcessor fallback: queued samples reach both output channels');
}

// Replay real OUT 254 bytes from the game's native driver using this emulator's ROM.
function checkNativeBeeper() {
    const build=path.join(port,'build');
    const binary=path.join(build,'sound-smoke.bin');
    if(!fs.existsSync(binary)) {
        console.log('Native replay skipped: build it with make -C c sound-smoke');
        return;
    }
    const symbols=Object.fromEntries([...fs.readFileSync(path.join(build,'sound-smoke.map'),'utf8')
        .matchAll(/^(\S+)\s*=\s*\$([0-9a-fA-F]+)/gm)].map(([,name,value])=>[name,parseInt(value,16)]));
    const memory=Buffer.alloc(65536);
    fs.readFileSync(path.join(port,'emu/roms/sinclair/48.rom')).copy(memory,0);
    fs.readFileSync(binary).copy(memory,0x8000);
    memory[0x5b00]=1;
    memory[0x5c48]=56;
    const dir=fs.mkdtempSync(path.join(os.tmpdir(),'hero-emu-audio-'));
    try {
        const image=path.join(dir,'memory.bin');
        const sounds=JSON.parse(fs.readFileSync(path.join(port,'assets/beeper-report.json'),'utf8')).sounds;
        for (let id=1;id<=sounds.length;id++) {
            memory[0x5b00]=id;
            fs.writeFileSync(image,memory);
            const output=execFileSync('z88dk-ticks',['-mz80','-pc','8000','-start',symbols._sound_begin.toString(16),
                '-end',symbols._sound_done.toString(16),'-counter','20000000','-iochar','254',image],{timeout:30000});
            const writes=[...output].filter(value=>value===15 || value===31);
            assert.ok(writes.includes(15) && writes.includes(31));
            assert.equal(new Set(levels(writes)).size,2);
            console.log(`Native ${sounds[id-1].name}: ${writes.length} ULA writes retain their speaker transitions in ZX84`);
        }
    } finally { fs.rmSync(dir,{recursive:true,force:true}); }
}

checkFallback().then(checkNativeBeeper).catch(error=>{console.error(error);process.exitCode=1;});
