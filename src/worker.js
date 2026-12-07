/**
 * esnayi-website Worker
 *
 * Serves the static site (via the Workers "assets" binding) and adds one
 * JSON API endpoint, POST /api/contact, used by the contact form on
 * index.html and en/index.html.
 *
 * The endpoint:
 *   - rejects anything that isn't a well-formed submission
 *   - silently "succeeds" on obvious bot traffic (honeypot field filled,
 *     or submitted implausibly fast) without emailing anything
 *   - verifies a Cloudflare Turnstile token
 *   - sends the message to info@esnayiibrahimli.com through Brevo's
 *     transactional email API (the same provider already used for
 *     sending mail from info@esnayiibrahimli.com)
 *
 * Required secrets (set in the Cloudflare dashboard under
 * Workers & Pages -> esnayi-website -> Settings -> Variables and Secrets,
 * never committed to this repo):
 *   - BREVO_API_KEY        Brevo "API Keys" (v3) key, NOT an SMTP key.
 *   - TURNSTILE_SECRET_KEY Secret key for the Turnstile widget used on
 *                          the contact form.
 */

const CONTACT_PATH = '/api/contact';
const RECIPIENT_EMAIL = 'info@esnayiibrahimli.com';
const RECIPIENT_NAME = 'Esnayi İbrahimli Şüküroğlu';
const MIN_SUBMIT_MS = 2500; // anything faster than this is almost certainly a bot

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);

    if (url.pathname === CONTACT_PATH) {
      return handleContact(request, env).catch((err) => {
        console.error('contact handler error', err);
        return jsonResponse({ ok: false, error: 'server_error' }, 500);
      });
    }

    // everything else is a static asset (HTML, images, etc.)
    return env.ASSETS.fetch(request);
  },
};

async function handleContact(request, env) {
  if (request.method !== 'POST') {
    return jsonResponse({ ok: false, error: 'method_not_allowed' }, 405);
  }

  let data;
  try {
    data = await request.json();
  } catch (e) {
    return jsonResponse({ ok: false, error: 'invalid_request' }, 400);
  }

  const name = typeof data.name === 'string' ? data.name.trim() : '';
  const email = typeof data.email === 'string' ? data.email.trim() : '';
  const phone = typeof data.phone === 'string' ? data.phone.trim() : '';
  const message = typeof data.message === 'string' ? data.message.trim() : '';
  const honeypot = typeof data.website === 'string' ? data.website.trim() : '';
  const renderedAt = Number(data.ts);
  const turnstileToken = typeof data.turnstileToken === 'string' ? data.turnstileToken : '';

  // --- silent bot traps: pretend success, send nothing ---
  if (honeypot) {
    return jsonResponse({ ok: true });
  }
  if (Number.isFinite(renderedAt) && Date.now() - renderedAt < MIN_SUBMIT_MS) {
    return jsonResponse({ ok: true });
  }

  // --- real validation (these errors are shown to the visitor) ---
  if (name.length < 2 || name.length > 200) {
    return jsonResponse({ ok: false, error: 'invalid_name' }, 400);
  }
  if (!isLikelyEmail(email)) {
    return jsonResponse({ ok: false, error: 'invalid_email' }, 400);
  }
  if (phone.length > 50) {
    return jsonResponse({ ok: false, error: 'invalid_phone' }, 400);
  }
  if (message.length > 5000) {
    return jsonResponse({ ok: false, error: 'invalid_message' }, 400);
  }
  if (!turnstileToken) {
    return jsonResponse({ ok: false, error: 'captcha_missing' }, 400);
  }

  const captchaOk = await verifyTurnstile(turnstileToken, request, env);
  if (!captchaOk) {
    return jsonResponse({ ok: false, error: 'captcha_failed' }, 400);
  }

  const sent = await sendViaBrevo({ name, email, phone, message }, env);
  if (!sent) {
    return jsonResponse({ ok: false, error: 'send_failed' }, 502);
  }

  return jsonResponse({ ok: true });
}

function isLikelyEmail(email) {
  return (
    typeof email === 'string' &&
    email.length > 0 &&
    email.length <= 320 &&
    /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)
  );
}

async function verifyTurnstile(token, request, env) {
  if (!env.TURNSTILE_SECRET_KEY) {
    console.error('TURNSTILE_SECRET_KEY secret is not set');
    return false;
  }
  const body = new URLSearchParams();
  body.set('secret', env.TURNSTILE_SECRET_KEY);
  body.set('response', token);
  const ip = request.headers.get('CF-Connecting-IP');
  if (ip) body.set('remoteip', ip);

  const resp = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body,
  });
  if (!resp.ok) return false;
  const result = await resp.json();
  return result.success === true;
}

async function sendViaBrevo({ name, email, phone, message }, env) {
  if (!env.BREVO_API_KEY) {
    console.error('BREVO_API_KEY secret is not set');
    return false;
  }

  const textContent = [
    'Web sitesi iletişim formu üzerinden yeni bir başvuru alındı.',
    '',
    `Ad Soyad: ${name}`,
    `E-posta: ${email}`,
    `Telefon: ${phone || '-'}`,
    '',
    'Mesaj:',
    message || '(mesaj yazılmadı)',
  ].join('\n');

  const payload = {
    sender: { name: 'esnayiibrahimli.com', email: RECIPIENT_EMAIL },
    to: [{ email: RECIPIENT_EMAIL, name: RECIPIENT_NAME }],
    replyTo: { email, name },
    subject: `Web sitesi üzerinden başvuru — ${name}`,
    textContent,
  };

  const resp = await fetch('https://api.brevo.com/v3/smtp/email', {
    method: 'POST',
    headers: {
      'api-key': env.BREVO_API_KEY,
      'Content-Type': 'application/json',
      Accept: 'application/json',
    },
    body: JSON.stringify(payload),
  });

  if (!resp.ok) {
    const errText = await resp.text().catch(() => '');
    console.error('Brevo send failed', resp.status, errText);
    return false;
  }
  return true;
}

function jsonResponse(obj, status = 200) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
  });
}
