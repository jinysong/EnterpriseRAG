# Why does an HTTPS client report a certificate hostname mismatch?

## Symptoms

A connection reaches port 443 but the client rejects the certificate for the requested hostname. This often appears after adding a new domain to a shared ingress.

## Diagnosis

```sh
curl -Iv --max-time 10 https://api.example.test/
getent hosts api.example.test
```

Use the intended hostname and review the certificate names in the client error. Compare the destination address with the expected ingress. A request by IP may select a default certificate because the hostname used for routing differs. Keep authorization headers out of traces.

## Resolution

Restore the intended DNS target or configure the ingress with the certificate covering that hostname. Retest with normal certificate verification from the original client and check that other hostnames on the listener still work.

## Escalation

Escalate if different addresses serve inconsistent certificates. Include the public hostname, endpoint address, issuer and observation time.
