import requests, os, time
BASE='http://127.0.0.1:8000'

def login():
    r = requests.post(BASE + '/auth/login', json={'email':'test@example.com','password':'test123'})
    r.raise_for_status(); return r.json()['token']

def test():
    tok = login(); headers={'Authorization': f'Bearer {tok}'}
    print('token len', len(tok))
    r = requests.post(BASE + '/carts', json={'title':'API Test Cart'}, headers=headers); r.raise_for_status(); cid=r.json()['cart_id']; print('cart',cid)
    # pick some question ids
    r2 = requests.get(BASE + '/questions', params={'q':'test'})
    r2.raise_for_status(); items = r2.json().get('items', [])
    qids = [it['id'] for it in items[:3]]
    print('adding', qids)
    r3 = requests.post(BASE + f'/carts/{cid}/items', json={'question_ids': qids}, headers=headers); r3.raise_for_status(); print('added', r3.json())
    r4 = requests.get(BASE + f'/carts/{cid}', headers=headers); r4.raise_for_status(); print('cart data', r4.json())

if __name__=='__main__': test()
