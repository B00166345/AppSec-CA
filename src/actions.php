<?php
function api(): void {
    header('Content-Type: application/json; charset=utf-8');
    header('Access-Control-Allow-Origin: *');
    $path=trim((string)($_GET['api']??''),'/');
    if($path==='health') {
        echo json_encode(['status'=>'ok','service'=>'North / Form API','version'=>'1.0']);
        return;

    }
    if($path==='products') {
        $items=products(trim((string)($_GET['q']??'')),trim((string)($_GET['category']??'')));
        $data=array_map(fn($p)=>['id'=>(int)$p['id'],'name'=>$p['name'],'category'=>$p['category'],'price'=>(float)$p['price'],'description'=>$p['description'],'image'=>$p['image'],'in_stock'=>(int)$p['stock']>0],$items);
        echo json_encode(['data'=>$data,'count'=>count($data)],JSON_UNESCAPED_SLASHES);
        return;

    }
    if($path==='articles') {
        $items=db()->query('SELECT id,title,category,excerpt,author,minutes,created_at FROM articles ORDER BY id DESC')->fetchAll();
        echo json_encode(['data'=>$items,'count'=>count($items)],JSON_UNESCAPED_SLASHES);
        return;

    }
    if(preg_match('~^articles/(\d+)$~',$path,$m)) {
        $s=db()->prepare('SELECT id,title,category,excerpt,body,author,minutes,created_at FROM articles WHERE id=?');
        $s->execute([(int)$m[1]]);
        $a=$s->fetch();
        if(!$a) {
            http_response_code(404);
            echo json_encode(['error'=>'Article not found']);
            return;

        }
        echo json_encode(['data'=>$a],JSON_UNESCAPED_SLASHES);
        return;

    }
    http_response_code(404);
    echo json_encode(['error'=>'Unknown endpoint','available'=>['/api/health','/api/products','/api/articles','/api/articles/{id}']]);

}

function action(): void {
    $a=(string)($_GET['action']??'');
    $postActions=['logout','cart_add','cart_update','login','register','forgot','reset','profile','comment','comment_delete','place_order','order_cancel','product_save','product_delete','article_save','article_delete','admin_setup','subscribe'];
    if(in_array($a,$postActions,true)) {
        if($_SERVER['REQUEST_METHOD']!=='POST') {
            http_response_code(405);
            header('Allow: POST');
            exit('Method not allowed');

        }
    }
    switch($a) {

    case 'cart_add':
        $id=(int)($_POST['id']??0);
        $qty=parse_quantity($_POST['qty']??null,1,10);
        if($qty===null) {
            notice('Choose a whole-number quantity from 1 to 10. Your bag was not changed.','error');
            redirect('?page=shop');
        }
        $s=db()->prepare('SELECT id FROM products WHERE id=?');
        $s->execute([$id]);
        if(!$s->fetchColumn()) {
            notice('That item is not available.','error');
            redirect('?page=shop');

        }
        $newQuantity=(int)($_SESSION['cart'][$id]??0)+$qty;
        if($newQuantity>10) {
            notice('A maximum of 10 of each item is allowed. Your bag was not changed.','error');
            redirect('?page=cart');
        }
        $_SESSION['cart'][$id]=$newQuantity;
        notice('A good choice. Added to your bag.');
        redirect('?page=cart');

    case 'cart_update':
        $id=(int)($_POST['id']??0);
        if(($_POST['remove']??'')==='1') {
            unset($_SESSION['cart'][$id]);
            notice('Item removed from your bag.');
            redirect('?page=cart');
        }
        $qty=parse_quantity($_POST['qty']??null,0,10);
        if($qty===null) {
            notice('Choose a whole-number quantity from 0 to 10. Your bag was not changed.','error');
            redirect('?page=cart');
        }
        if($qty)$_SESSION['cart'][$id]=$qty;
        else unset($_SESSION['cart'][$id]);
        notice('Your bag has been updated.');
        redirect('?page=cart');

    case 'login':
        $emailInput=$_POST['email']??'';
        $email=is_string($emailInput)?strtolower(trim($emailInput)):'';
        $email=substr($email,0,254);
        $s=db()->prepare('SELECT * FROM users WHERE email=?');
        $s->execute([$email]);
        $u=$s->fetch();
        $passwordInput=$_POST['password']??'';
        $password=is_string($passwordInput)?$passwordInput:'';
        $storedHash=$u?$u['password']:dummy_password_hash();
        $passwordMatches=verify_password($password,(string)$storedHash);
        $now=time();
        $lock=db()->prepare('SELECT locked_until FROM login_locks WHERE email=?');
        $lock->execute([$email]);
        $lockedUntil=(int)($lock->fetchColumn()?:0);
        if($lockedUntil>$now) {
            log_login_attempt($email,false,'locked',false);
            notice('This account is temporarily locked after too many failed sign-in attempts. Please try again in 15 minutes.','error');
            redirect('?page=login');
        }
        if($u&&$passwordMatches&&password_is_valid($password)) {
            if(password_needs_rehash($u['password'],password_algorithm(),password_hash_options())) {
                $s=db()->prepare('UPDATE users SET password=? WHERE id=?');
                $s->execute([password_hash_value($password),$u['id']]);
            }
            log_login_attempt($email,true,'success',false);
            $s=db()->prepare('UPDATE login_attempts SET counts_toward_lock=0 WHERE email=? AND counts_toward_lock=1');
            $s->execute([$email]);
            $s=db()->prepare('DELETE FROM login_locks WHERE email=?');
            $s->execute([$email]);
            session_regenerate_id(true);
            rotate_csrf();
            $_SESSION['uid']=$u['id'];
            $_SESSION['auth_version']=(int)$u['auth_version'];
            if($u['role']==='admin') $_SESSION['admin_reauth_at']=$now;
            else unset($_SESSION['admin_reauth_at']);
            notice('Welcome back, '.$u['name'].'.');
            redirect(($_GET['next']??'')==='checkout'?'?page=checkout':'?page=account');

        }
        $needsPasswordReset=$u&&$passwordMatches;
        log_login_attempt($email,false,$needsPasswordReset?'password_policy':'invalid_credentials',true);
        $count=db()->prepare('SELECT COUNT(*) FROM login_attempts WHERE email=? AND success=0 AND counts_toward_lock=1 AND attempted_at>?');
        $count->execute([$email,$now-LOGIN_WINDOW_SECONDS]);
        $attemptCount=(int)$count->fetchColumn();
        if($attemptCount>=5) {
            $s=db()->prepare('INSERT INTO login_locks(email,locked_until) VALUES(?,?) ON CONFLICT(email) DO UPDATE SET locked_until=excluded.locked_until');
            $s->execute([$email,$now+LOGIN_LOCK_SECONDS]);
            notice('Too many failed sign-in attempts. Please try again in 15 minutes.','error');
            redirect('?page=login');
        }
        notice($needsPasswordReset?'Please reset your password before signing in.':'Those details do not match an account. Please try again.','error');
        redirect('?page=login');

    case 'register':
        $nameInput=$_POST['name']??'';
        $emailInput=$_POST['email']??'';
        $passwordInput=$_POST['password']??'';
        $name=is_string($nameInput)?trim($nameInput):'';
        $email=is_string($emailInput)?strtolower(trim($emailInput)):'';
        $pw=is_string($passwordInput)?$passwordInput:'';
        $valid=$name!==''&&strlen($name)<=120&&filter_var($email,FILTER_VALIDATE_EMAIL)&&strlen($email)<=254&&password_is_valid($pw);
        $response='If an account can be created with those details, it is ready. You can now sign in.';
        if(!$valid) {
            rotate_csrf();
            notice($response);
            redirect('?page=register');
        }
        $hash=password_hash_value($pw);
        try {
            $s=db()->prepare('INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)');
            $s->execute([$name,$email,$hash,'customer']);

        }
        catch(PDOException $e) {
            rotate_csrf();
            notice($response);
            redirect('?page=register');

        }
        rotate_csrf();
        notice($response);
        redirect('?page=register');

    case 'logout':
        $_SESSION=[];
        session_regenerate_id(true);
        rotate_csrf();
        notice('You have signed out. See you soon.');
        redirect('?');

    case 'forgot':
        $emailInput=$_POST['email']??'';
        $email=$emailInput ? (is_string($emailInput)?substr(strtolower(trim($emailInput)),0,254):'') : '';
        $token=bin2hex(random_bytes(32));
        $s=db()->prepare('INSERT OR REPLACE INTO resets(email,token,expires) VALUES(?,?,?)');
        $s->execute([$email,hash('sha256',$token),time()+1800]);
        $_SESSION['demo_reset']='?page=reset&token='.$token;
        notice('If an account exists for that address, a reset link is ready.');
        redirect('?page=forgot');

    case 'reset':
        $tokenInput=$_POST['token']??'';
        $passwordInput=$_POST['password']??'';
        $confirmInput=$_POST['confirm']??'';
        $token=is_string($tokenInput)?$tokenInput:'';
        $pw=is_string($passwordInput)?$passwordInput:'';
        $confirm=is_string($confirmInput)?$confirmInput:'';
        if(!password_is_valid($pw)||$pw!==$confirm) {
            notice('Passwords must match and contain 12 to 64 characters.','error');
            redirect('?page=reset&token='.urlencode($token));

        }
        if(!preg_match('/\A[a-f0-9]{64}\z/i',$token)) {
            notice('That reset link has expired. Request a new one.','error');
            redirect('?page=forgot');

        }
        $tokenHash=hash('sha256',$token);
        $passwordHash=password_hash_value($pw);
        $pdo=db();
        $pdo->exec('BEGIN IMMEDIATE TRANSACTION');
        try {
            $s=$pdo->prepare('SELECT email FROM resets WHERE token=? AND expires>?');
            $s->execute([$tokenHash,time()]);
            $email=$s->fetchColumn();
            if($email===false) {
                $pdo->exec('ROLLBACK');
                notice('That reset link has expired. Request a new one.','error');
                redirect('?page=forgot');
            }
            $s=$pdo->prepare('UPDATE users SET password=?,auth_version=auth_version+1 WHERE email=?');
            $s->execute([$passwordHash,(string)$email]);
            $s=$pdo->prepare('DELETE FROM resets WHERE email=? AND token=?');
            $s->execute([(string)$email,$tokenHash]);
            $pdo->exec('COMMIT');
        }
        catch(Throwable $e) {
            if($pdo->inTransaction()) $pdo->rollBack();
            throw $e;
        }
        unset($_SESSION['demo_reset']);
        notice('If a matching account exists, its password has been updated. You can sign in now.');
        redirect('?page=login');

    case 'profile':
        $u=require_login();
        $name=trim((string)($_POST['name']??''));
        $bio=trim((string)($_POST['bio']??''));
        if(!$name) {
            notice('Name cannot be empty.','error');
            redirect('?page=account');

        }
        $s=db()->prepare('UPDATE users SET name=?,bio=? WHERE id=?');
        $s->execute([$name,$bio,$u['id']]);
        notice('Your profile has been updated.');
        redirect('?page=account');

    case 'comment':
        $u=require_login();
        $body=trim((string)($_POST['body']??''));
        $article=(int)($_POST['article_id']??0);
        $check=db()->prepare('SELECT id FROM articles WHERE id=?');
        $check->execute([$article]);
        if(!$check->fetchColumn()||$body===''||strlen($body)>1000) {
            notice('Check your note and try again.','error');
            redirect('?page=journal');

        }
        $s=db()->prepare('INSERT INTO comments(article_id,user_id,body) VALUES(?,?,?)');
        $s->execute([$article,$u['id'],$body]);
        notice('Your note is part of the conversation.');
        redirect('?page=article&id='.$article);

    case 'comment_delete':
        $u=require_login();
        $id=(int)($_POST['id']??0);
        if($u['role']==='admin') {
            require_admin_reauth();
            $s=db()->prepare('DELETE FROM comments WHERE id=?');
            $s->execute([$id]);

        }
        else {
            $s=db()->prepare('DELETE FROM comments WHERE id=? AND user_id=?');
            $s->execute([$id,$u['id']]);

        }
        notice($s->rowCount()?'The note was removed.':'You cannot remove that note.','error');
        redirect($u['role']==='admin'?'?page=admin#comments':'?page=article&id='.(int)($_POST['article_id']??1));

    case 'place_order':
        $u=require_login();
        $cart=$_SESSION['cart']??[];
        $lines=[];
        $total=0;
        foreach($cart as $id=>$qty) {
            $s=db()->prepare('SELECT * FROM products WHERE id=?');
            $s->execute([$id]);
            if($p=$s->fetch()) {
                $qty=max(1,min(10,(int)$qty));
                $lines[]=$qty.' × '.$p['name'].' — '.money($p['price']*$qty);
                $total+=$p['price']*$qty;

            }

        }
        if(!$lines)redirect('?page=cart');
        $address=trim((string)($_POST['address']??''));
        $city=trim((string)($_POST['city']??''));
        $postal=trim((string)($_POST['postal']??''));
        if(!$address||!$city||!$postal) {
            notice('Complete the delivery address before placing the order.','error');
            redirect('?page=checkout');

        }
        $s=db()->prepare('INSERT INTO orders(user_id,items,total,address) VALUES(?,?,?,?)');
        $s->execute([$u['id'],implode("\n",$lines),$total,$address."\n".$city." ".$postal]);
        unset($_SESSION['cart']);
        notice('Order received. This demo checkout did not charge a payment method.');
        redirect('?page=account');

    case 'order_cancel':
        $u=require_login();
        $id=(int)($_POST['id']??0);
        $s=db()->prepare("UPDATE orders SET status='Cancelled' WHERE id=? AND user_id=? AND status='Processing'");
        $s->execute([$id,$u['id']]);
        notice($s->rowCount()?'Your order was cancelled.':'That order cannot be cancelled.','error');
        redirect('?page=account#orders');

    case 'product_save':
        require_admin_reauth();
        $id=(int)($_POST['id']??0);
        $d=[trim((string)($_POST['name']??'')),trim((string)($_POST['category']??'')),(float)($_POST['price']??0),trim((string)($_POST['description']??'')),trim((string)($_POST['image']??'')),max(0,(int)($_POST['stock']??0)),(int)($_POST['featured']??0)];
        if(!$d[0]||!$d[1]||$d[2]<=0||!filter_var($d[4],FILTER_VALIDATE_URL)) {
            notice('Check product name, category, price and image URL.','error');
            redirect('?page=admin');

        }
        if($id) {
            $s=db()->prepare('UPDATE products SET name=?,category=?,price=?,description=?,image=?,stock=?,featured=? WHERE id=?');
            $s->execute([...$d,$id]);

        }
        else {
            $s=db()->prepare('INSERT INTO products(name,category,price,description,image,stock,featured) VALUES(?,?,?,?,?,?,?)');
            $s->execute($d);

        }
        notice($id?'Product updated.':'Product created.');
        redirect('?page=admin');

    case 'product_delete':
        require_admin_reauth();
        $s=db()->prepare('DELETE FROM products WHERE id=?');
        $s->execute([(int)($_POST['id']??0)]);
        notice('Product removed.');
        redirect('?page=admin');

    case 'article_save':
        require_admin_reauth();
        $id=(int)($_POST['id']??0);
        $d=[trim((string)($_POST['title']??'')),trim((string)($_POST['category']??'')),trim((string)($_POST['excerpt']??'')),trim((string)($_POST['body']??'')),trim((string)($_POST['author']??'')),max(1,min(90,(int)($_POST['minutes']??5)))];
        if(!$d[0]||!$d[1]||!$d[2]||!$d[3]||!$d[4]) {
            notice('Complete all article fields.','error');
            redirect('?page=admin');

        }
        if($id) {
            $s=db()->prepare('UPDATE articles SET title=?,category=?,excerpt=?,body=?,author=?,minutes=? WHERE id=?');
            $s->execute([...$d,$id]);

        }
        else {
            $s=db()->prepare('INSERT INTO articles(title,category,excerpt,body,author,minutes) VALUES(?,?,?,?,?,?)');
            $s->execute($d);

        }
        notice($id?'Article updated.':'Article published.');
        redirect('?page=admin');

    case 'article_delete':
        require_admin_reauth();
        $id=(int)($_POST['id']??0);
        $s=db()->prepare('DELETE FROM comments WHERE article_id=?');
        $s->execute([$id]);
        $s=db()->prepare('DELETE FROM articles WHERE id=?');
        $s->execute([$id]);
        notice('Article and its comments removed.');
        redirect('?page=admin');

    case 'admin_setup':
        $u=require_login();
        $email=strtolower(trim((string)getenv('ADMIN_EMAIL')));
        $key=(string)getenv('ADMIN_SETUP_KEY');
        $submittedInput=$_POST['admin_setup_key']??'';
        $submitted=is_string($submittedInput)?$submittedInput:'';
        if(!admin_setup_available()||!$email||strlen($key)<24||!hash_equals($key,$submitted)||strtolower($u['email'])!==$email) {
            log_security_event('admin_setup_denied',(int)$u['id'],'First-admin setup was unavailable or failed validation.');
            http_response_code(403);
            exit('Admin setup is not authorized.');

        }
        $pdo=db();
        $pdo->exec('BEGIN IMMEDIATE TRANSACTION');
        try {
            $admins=(int)$pdo->query("SELECT COUNT(*) FROM users WHERE role='admin'")->fetchColumn();
            if($admins!==0) {
                $pdo->exec('ROLLBACK');
                log_security_event('admin_setup_denied',(int)$u['id'],'An administrator already exists.');
                http_response_code(403);
                exit('Administrator setup is already complete.');
            }
            $s=$pdo->prepare("UPDATE users SET role='admin' WHERE id=? AND role='customer'");
            $s->execute([$u['id']]);
            $pdo->exec('COMMIT');
        }
        catch(Throwable $e) {
            if($pdo->inTransaction()) $pdo->rollBack();
            throw $e;
        }
        session_regenerate_id(true);
        rotate_csrf();
        $_SESSION['uid']=$u['id'];
        $_SESSION['auth_version']=(int)$u['auth_version'];
        $_SESSION['admin_reauth_at']=time();
        notice('Administrator access enabled.');
        redirect('?page=admin');

    case 'subscribe':
        notice('You are on the list. We’ll write only when there is something worth saying.');
        redirect('?');

default:page_not_found();

    }

}

function route(): void {
    if(isset($_GET['api'])) {
        api();
        return;

    }
    if(isset($_GET['action'])) {
        action();
        return;

    }
    switch((string)($_GET['page']??'home')) {
    case 'home':
        page_home();
        break;
    case 'shop':
        page_shop();
        break;
    case 'product':
        page_product();
        break;
    case 'cart':
        page_cart();
        break;
    case 'checkout':
        page_checkout();
        break;
    case 'login':
        case 'register':page_login();
        break;
    case 'forgot':
        page_forgot();
        break;
    case 'reset':
        page_reset();
        break;
    case 'account':
        page_account();
        break;
    case 'journal':
        page_journal();
        break;
    case 'article':
        page_article();
        break;
    case 'about':
        page_about();
        break;
    case 'api':
        page_api();
        break;
    case 'admin':
        page_admin();
        break;
        default:http_response_code(404);
        page_not_found();

    }

}

route();

