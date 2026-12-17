// Node.js 20+. Offline by default. No API key, wallet connection or signing.
// --live sends both public addresses in the URL path, which servers may log.
// https://doc.netts.io/api/v2/endpoints/usdt-public
import { createHash } from 'node:crypto';
import { pathToFileURL } from 'node:url';

const sample = {
  energy_needed: 130285,
  bandwidth_needed: 345,
  energy_with_buffer: 131000,
  bandwidth_with_buffer: 360,
};

const base58 = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz';
const sha256 = bytes => createHash('sha256').update(bytes).digest();

function isTronAddress(value) {
  if (typeof value !== 'string' || value.length !== 34 || !value.startsWith('T')) return false;
  let decoded = 0n;
  for (const char of value) {
    const digit = base58.indexOf(char);
    if (digit < 0) return false;
    decoded = decoded * 58n + BigInt(digit);
  }
  // Base58Check encodes a 21-byte TRON payload and a four-byte checksum.
  const bytes = Buffer.from(decoded.toString(16).padStart(50, '0'), 'hex');
  if (bytes.length !== 25 || bytes[0] !== 0x41) return false;
  const hash = sha256(sha256(bytes.subarray(0, 21)));
  return hash.subarray(0, 4).equals(bytes.subarray(21));
}

function requirements(payload) {
  const raw = payload?.data?.requirements;
  const result = {};
  for (const key of Object.keys(sample)) {
    const value = raw?.[key];
    if (payload?.status !== 'success' || !Number.isSafeInteger(value) || value <= 0) {
      throw new Error('Invalid resource estimate from Netts.');
    }
    result[key] = value;
  }
  if (result.energy_with_buffer < result.energy_needed ||
      result.bandwidth_with_buffer < result.bandwidth_needed) {
    throw new Error('Inconsistent resource buffers from Netts.');
  }
  return result;
}

export async function estimate(args, env, request = fetch) {
  if (args.length === 0) return { ...sample };
  if (args.length !== 1 || args[0] !== '--live') {
    throw new Error('Usage: node examples/usdt-estimate.mjs [--live]');
  }
  const { TRON_SENDER: sender, TRON_RECEIVER: receiver } = env;
  if (!isTronAddress(sender) || !isTronAddress(receiver) || sender === receiver) {
    throw new Error('Set TRON_SENDER and TRON_RECEIVER to two distinct public TRON addresses.');
  }

  let response;
  try {
    response = await request(`https://netts.io/apiv2/usdt/${sender}&${receiver}`, {
      method: 'GET', redirect: 'error', signal: AbortSignal.timeout(30_000),
    });
  } catch {
    throw new Error('Could not reach Netts or request timed out.');
  }
  if (response.status === 429) {
    const seconds = response.headers.get('retry-after');
    const wait = /^\d{1,6}$/.test(seconds) ? `in ${seconds} seconds` : 'later';
    throw new Error(`Rate limited. Try again ${wait}.`);
  }
  if (response.status !== 200) throw new Error('Netts could not return an estimate.');
  let payload;
  try {
    payload = await response.json();
  } catch {
    throw new Error('Could not read the Netts response.');
  }
  return requirements(payload);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const args = process.argv.slice(2);
    const result = await estimate(args, process.env);
    if (!args.length) console.error('Offline example. These are illustrative requirements.');
    console.log(JSON.stringify(result, null, 2));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
