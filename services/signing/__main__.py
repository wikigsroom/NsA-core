"""Local process entry point; the independently configured TLS proxy stays external."""
import os
import uvicorn

if __name__ == '__main__':
    uvicorn.run('signing.main:create_signer_app', factory=True,
                host=os.environ.get('NSA_SIGNER_BIND', '127.0.0.1'),
                port=int(os.environ.get('NSA_SIGNER_PORT', '8090')), access_log=False)
