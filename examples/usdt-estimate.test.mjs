import assert from 'node:assert/strict';
import test from 'node:test';
import { estimate } from './usdt-estimate.mjs';

// Synthetic Base58Check fixtures for payloads of repeated bytes. No network calls.
const env = {
  TRON_SENDER: 'TA4Wt1DUCqz6YegbnsmqsWC5uUfbdBqPxm',
  TRON_RECEIVER: 'TA9pkx4DFxrEw8JZzUtyDrh2uAat1LDuJL',
};
const resources = {
  energy_needed: 64285, bandwidth_needed: 345,
  energy_with_buffer: 65000, bandwidth_with_buffer: 360,
};
const live = request => estimate(['--live'], env, request);

test('no network without an explicit flag and two valid distinct addresses', async t => {
  const request = t.mock.fn();
  assert.equal((await estimate([], env, request)).energy_needed, 130285);
  await assert.rejects(estimate(['--live', 'extra'], env, request), /Usage/);
  for (const receiver of [undefined, env.TRON_SENDER, 'T' + '0'.repeat(33),
                          env.TRON_RECEIVER.slice(0, -1) + 'K']) {
    await assert.rejects(estimate(['--live'], { ...env, TRON_RECEIVER: receiver }, request), /distinct/);
  }
  assert.equal(request.mock.callCount(), 0);
});

test('GET uses the documented path and returns only resource amounts', async () => {
  const result = await live(async (url, options) => {
    assert.equal(url, `https://netts.io/apiv2/usdt/${env.TRON_SENDER}&${env.TRON_RECEIVER}`);
    assert.equal(options.method, 'GET');
    assert.equal(options.redirect, 'error');
    assert.ok(options.signal instanceof AbortSignal);
    return Response.json({
      status: 'success',
      data: { sender: env.TRON_SENDER, requirements: { ...resources, receiver_has_usdt: true } },
    });
  });
  assert.deepEqual(result, resources);
});

test('rejects malformed results and inconsistent buffers', async () => {
  for (const patch of [{ energy_needed: -1 }, { energy_needed: '64285' },
                       { bandwidth_needed: 1.5 }, { energy_with_buffer: 1 }, { bandwidth_with_buffer: null }]) {
    const data = { requirements: { ...resources, ...patch } };
    await assert.rejects(live(async () => Response.json({ status: 'success', data })), /Invalid|Inconsistent/);
  }
  await assert.rejects(live(async () => Response.json({ status: 'error' })), /Invalid/);
  await assert.rejects(live(async () => Response.json({ status: 'success' })), /Invalid/);
});

test('errors omit addresses, raw server messages and network details', async t => {
  const request = t.mock.fn(async () => new Response(env.TRON_SENDER, {
    status: 429, headers: { 'Retry-After': '7' },
  }));
  await assert.rejects(live(request), /^Error: Rate limited\. Try again in 7 seconds\.$/);
  assert.equal(request.mock.callCount(), 1);
  await assert.rejects(live(async () => new Response(env.TRON_SENDER, { status: 400 })),
    /^Error: Netts could not return an estimate\.$/);
  await assert.rejects(live(async () => new Response(env.TRON_SENDER)),
    /^Error: Could not read the Netts response\.$/);
  await assert.rejects(live(async url => { throw new Error(url); }),
    /^Error: Could not reach Netts or request timed out\.$/);
});
