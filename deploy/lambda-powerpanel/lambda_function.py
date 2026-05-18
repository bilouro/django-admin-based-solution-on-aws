import os
import json
import base64
import boto3
from urllib.parse import parse_qs
from datetime import datetime

EC2_INSTANCE_ID = os.environ['EC2_INSTANCE_ID']
RDS_INSTANCE_ID = os.environ['RDS_INSTANCE_ID']
ADMIN_PASSWORD = os.environ['ADMIN_PASSWORD']
REGION = os.environ.get('REGION', 'sa-east-1')

ec2 = boto3.client('ec2', region_name=REGION)
rds = boto3.client('rds', region_name=REGION)


def get_status():
    status = {'ec2': 'unknown', 'rds': 'unknown'}
    try:
        r = ec2.describe_instances(InstanceIds=[EC2_INSTANCE_ID])
        status['ec2'] = r['Reservations'][0]['Instances'][0]['State']['Name']
    except Exception as e:
        status['ec2'] = f'erro: {str(e)[:50]}'
    try:
        r = rds.describe_db_instances(DBInstanceIdentifier=RDS_INSTANCE_ID)
        status['rds'] = r['DBInstances'][0]['DBInstanceStatus']
    except Exception as e:
        status['rds'] = f'erro: {str(e)[:50]}'
    return status


def start_all():
    out = []
    try:
        ec2.start_instances(InstanceIds=[EC2_INSTANCE_ID])
        out.append('EC2 iniciando (~30s)')
    except Exception as e:
        out.append(f'EC2: {str(e)[:80]}')
    try:
        rds.start_db_instance(DBInstanceIdentifier=RDS_INSTANCE_ID)
        out.append('RDS iniciando (~5min)')
    except Exception as e:
        msg = str(e)
        if 'InvalidDBInstanceState' in msg:
            out.append('RDS já está rodando ou em transição')
        else:
            out.append(f'RDS: {msg[:80]}')
    return out


def stop_all():
    out = []
    try:
        ec2.stop_instances(InstanceIds=[EC2_INSTANCE_ID])
        out.append('EC2 parando (~30s)')
    except Exception as e:
        out.append(f'EC2: {str(e)[:80]}')
    try:
        rds.stop_db_instance(DBInstanceIdentifier=RDS_INSTANCE_ID)
        out.append('RDS parando (~5min)')
    except Exception as e:
        msg = str(e)
        if 'InvalidDBInstanceState' in msg:
            out.append('RDS já está parado ou em transição')
        else:
            out.append(f'RDS: {msg[:80]}')
    return out


def state_class(state):
    if state in ('running', 'available'):
        return 'ok'
    if state == 'stopped':
        return 'stopped'
    return 'pending'


def render_page(message=None, msg_kind='info'):
    s = get_status()
    now_utc = datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')
    msg_html = ''
    if message:
        msg_html = f'<div class="msg {msg_kind}">{message}</div>'

    ec2_cls = state_class(s['ec2'])
    rds_cls = state_class(s['rds'])

    html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>Your Org · Controle</title>
<style>
*{{box-sizing:border-box}}
body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;max-width:500px;margin:40px auto;padding:20px;background:#eef1f5;color:#2b2b2b}}
h1{{font-size:22px;margin:0 0 20px}}
.card{{background:#fff;border-radius:12px;padding:28px;box-shadow:0 4px 18px rgba(0,0,0,.08)}}
.logo{{text-align:center;margin:0 0 18px}}
.logo img{{max-width:100%;height:auto}}
.row{{display:flex;justify-content:space-between;align-items:center;padding:12px 0;border-bottom:1px solid #f0f0f0}}
.row:last-child{{border-bottom:none}}
.badge{{display:inline-block;padding:5px 12px;border-radius:20px;font-size:13px;font-weight:600}}
.badge.ok{{background:#d4edda;color:#155724}}
.badge.stopped{{background:#f8d7da;color:#721c24}}
.badge.pending{{background:#fff3cd;color:#856404}}
label{{display:block;margin:18px 0 6px;font-weight:600;font-size:14px}}
input[type=password]{{width:100%;padding:12px;border:1px solid #ddd;border-radius:8px;font-size:16px}}
.btns{{display:flex;gap:10px;margin-top:18px}}
button{{flex:1;padding:14px;border:none;border-radius:8px;font-size:15px;font-weight:700;cursor:pointer;color:#fff}}
.bstart{{background:#28a745}}
.bstart:hover{{background:#218838}}
.bstop{{background:#dc3545}}
.bstop:hover{{background:#c82333}}
.msg{{padding:12px 14px;border-radius:8px;margin:14px 0;font-size:14px}}
.msg.ok{{background:#d1ecf1;color:#0c5460;border-left:4px solid #17a2b8}}
.msg.err{{background:#f8d7da;color:#721c24;border-left:4px solid #dc3545}}
.foot{{margin-top:22px;font-size:12px;color:#8a8a8a;text-align:center;line-height:1.5}}
</style>
</head>
<body>
<div class="card">
<h1>Controle de ambiente</h1>
{msg_html}
<div class="row"><strong>EC2 (app-prod)</strong><span class="badge {ec2_cls}">{s['ec2']}</span></div>
<div class="row"><strong>RDS (app-db)</strong><span class="badge {rds_cls}">{s['rds']}</span></div>
<form method="POST" action="">
<label>Senha</label>
<input type="password" name="password" required autocomplete="current-password">
<div class="btns">
<button type="submit" name="action" value="start" class="bstart">🟢 LIGAR TUDO</button>
<button type="submit" name="action" value="stop" class="bstop">🔴 DESLIGAR TUDO</button>
</div>
</form>
<div class="foot">
Atualizado: {now_utc}<br>
Automação: desliga 18h BRT, liga 9h BRT (todo dia).
</div>
</div>
</body>
</html>
"""
    return html


def handle_http(event):
    method = event.get('requestContext', {}).get('http', {}).get('method', 'GET')
    src_ip = event.get('requestContext', {}).get('http', {}).get('sourceIp', '?')

    if method == 'GET':
        return _resp(200, render_page())

    body = event.get('body', '') or ''
    if event.get('isBase64Encoded'):
        body = base64.b64decode(body).decode('utf-8', errors='replace')

    params = parse_qs(body)
    password = (params.get('password') or [''])[0]
    action = (params.get('action') or [''])[0]

    print(f'[HTTP] {datetime.utcnow().isoformat()} ip={src_ip} action={action} pw_ok={password == ADMIN_PASSWORD}')

    if password != ADMIN_PASSWORD:
        return _resp(200, render_page('❌ Senha incorreta.', msg_kind='err'))

    if action == 'start':
        return _resp(200, render_page('✅ ' + ' | '.join(start_all())))
    if action == 'stop':
        return _resp(200, render_page('✅ ' + ' | '.join(stop_all())))
    return _resp(400, render_page('Ação desconhecida.', msg_kind='err'))


def handle_scheduled(event):
    action = event.get('action', '').lower()
    print(f'[SCHEDULED] {datetime.utcnow().isoformat()} action={action}')
    if action == 'start':
        return {'action': 'start', 'results': start_all(), 'status': get_status()}
    if action == 'stop':
        return {'action': 'stop', 'results': stop_all(), 'status': get_status()}
    return {'error': f'unknown action {action}'}


def _resp(status, body_html):
    return {
        'statusCode': status,
        'headers': {'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store'},
        'body': body_html,
    }


def handler(event, context):
    if 'requestContext' in event:
        return handle_http(event)
    return handle_scheduled(event)
