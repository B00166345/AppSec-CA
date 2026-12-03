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
        verify_csrf();

    }
    switch($a) {

    case 'cart_add':
        $id=(int)($_POST['id']??0);
        $qty=max(1,min(10,(int)($_POST['qty']??1)));
        $s=db()->prepare('SELECT id FROM products WHERE id=?');
        $s->execute([$id]);
        if(!$s->fetchColumn()) {
            notice('That item is not available.','error');
            redirect('?page=shop');

        }
        $_SESSION['cart'][$id]=min(10,($_SESSION['cart'][$id]??0)+$qty);
        notice('A good choice. Added to your bag.');
        redirect('?page=cart');

    case 'cart_update':
        $id=(int)($_POST['id']??0);
        $qty=max(0,min(10,(int)($_POST['qty']??0)));
        if($qty)$_SESSION['cart'][$id]=$qty;
        else unset($_SESSION['cart'][$id]);
        notice('Your bag has been updated.');
        redirect('?page=cart');

    case 'login':
        $s=db()->prepare('SELECT * FROM users WHERE email=?');
        $s->execute([strtolower(trim((string)($_POST['email']??'')))]);
        $u=$s->fetch();
        if($u&&password_verify((string)($_POST['password']??''),$u['password'])) {
            session_regenerate_id(true);
            $_SESSION['uid']=$u['id'];
            notice('Welcome back, '.$u['name'].'.');
            redirect(($_GET['next']??'')==='checkout'?'?page=checkout':'?page=account');

        }
        notice('Those details do not match an account. Please try again.','error');
        redirect('?page=login');

    case 'register':
        $name=trim((string)($_POST['name']??''));
        $email=strtolower(trim((string)($_POST['email']??'')));
        $pw=(string)($_POST['password']??'');
        if(!$name||!filter_var($email,FILTER_VALIDATE_EMAIL)||strlen($pw)<8) {
            notice('Enter a valid name and email, and a password of at least 8 characters.','error');
            redirect('?page=register');

        }
        try {
            $s=db()->prepare('INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)');
            $s->execute([$name,$email,password_hash($pw,PASSWORD_DEFAULT),'customer']);

        }
        catch(PDOException $e) {
            notice('That email is already registered. Try signing in instead.','error');
            redirect('?page=register');

        }
        session_regenerate_id(true);
        $_SESSION['uid']=(int)db()->lastInsertId();
        notice('Welcome to North / Form, '.$name.'.');
        redirect('?page=account');

    case 'logout':
        $_SESSION=[];
        session_regenerate_id(true);
        notice('You have signed out. See you soon.');
        redirect('?');

    case 'forgot':
        $email=strtolower(trim((string)($_POST['email']??'')));
        $s=db()->prepare('SELECT id FROM users WHERE email=?');
        $s->execute([$email]);
        if($s->fetchColumn()) {
            $token=bin2hex(random_bytes(24));
            $s=db()->prepare('INSERT OR REPLACE INTO resets(email,token,expires) VALUES(?,?,?)');
            $s->execute([$email,$token,time()+3600]);
            $_SESSION['demo_reset']='?page=reset&token='.$token;

        }
        notice('If an account exists for that address, a reset link is ready.');
        redirect('?page=forgot');

    case 'reset':
        $token=(string)($_POST['token']??'');
        $pw=(string)($_POST['password']??'');
        $confirm=(string)($_POST['confirm']??'');
        if(strlen($pw)<8||$pw!==$confirm) {
            notice('Passwords must match and be at least 8 characters.','error');
            redirect('?page=reset&token='.urlencode($token));

        }
        $s=db()->prepare('SELECT email FROM resets WHERE token=? AND expires>?');
        $s->execute([$token,time()]);
        $email=$s->fetchColumn();
        if(!$email) {
            notice('That reset link has expired. Request a new one.','error');
            redirect('?page=forgot');

        }
        $s=db()->prepare('UPDATE users SET password=? WHERE email=?');
        $s->execute([password_hash($pw,PASSWORD_DEFAULT),$email]);
        $s=db()->prepare('DELETE FROM resets WHERE email=?');
        $s->execute([$email]);
        unset($_SESSION['demo_reset']);
        notice('Password updated. You can sign in now.');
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
        require_admin();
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
        require_admin();
        $s=db()->prepare('DELETE FROM products WHERE id=?');
        $s->execute([(int)($_POST['id']??0)]);
        notice('Product removed.');
        redirect('?page=admin');

    case 'article_save':
        require_admin();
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
        require_admin();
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
        $submitted=(string)($_POST['admin_setup_key']??'');
        if(!$email||strlen($key)<24||!hash_equals($key,$submitted)||strtolower($u['email'])!==$email) {
            http_response_code(403);
            exit('Admin setup is not authorized.');

        }
        $s=db()->prepare("UPDATE users SET role='admin' WHERE id=?");
        $s->execute([$u['id']]);
        session_regenerate_id(true);
        $_SESSION['uid']=$u['id'];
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

