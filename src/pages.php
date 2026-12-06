<?php
function page_home(): void {
    $featured=array_slice(products(),0,4);
    ob_start();
    ?>
<main>
<section class="hero">
<div class="hero-copy">
<span class="eyebrow">
<i>
</i> A MORE CONSIDERED COLLECTION</span>
<h1>Good things,<br>
<em>well chosen.</em>
</h1>
<p>Objects for the everyday, made with care and chosen to stay. Meet a slower, more thoughtful way to shop.</p>
<div class="hero-actions">
<a class="button dark" href="?page=shop">Explore the collection <span>↗</span>
</a>
<a class="text-link" href="?page=about">A note on how we choose <span>→</span>
</a>
</div>
<div class="hero-proof">
<span>✳ &nbsp;Thoughtfully sourced</span>
<span>✳ &nbsp;Made to last</span>
<span>✳ &nbsp;A little less, a lot better</span>
</div>
</div>
<div class="hero-image">
<img src="https://images.unsplash.com/photo-1600210492486-724fe5c67fb0?auto=format&fit=crop&w=1500&q=90" alt="Warm, considered living room with natural materials">
<div class="image-caption">
<span>01 / THE SLOW LIVING EDITION</span>
<span>ROOM TO BREATHE&nbsp; ↗</span>
</div>
<div class="float-note">MADE FOR<br>THE LONG<br>
<em>WAY ROUND.</em>
<b>✳</b>
</div>
</div>
<div class="hero-index">01 — 04</div>
</section>
<section class="ticker">
<div>LESS, BUT BETTER <i>✳</i> OBJECTS WITH INTENTION <i>✳</i> THE EVERYDAY, ELEVATED <i>✳</i> LESS, BUT BETTER <i>✳</i> OBJECTS WITH INTENTION <i>✳</i>
</div>
</section>
<section class="section featured">
<div class="section-heading">
<div>
<span class="eyebrow">A FEW THINGS WE LOVE</span>
<h2>The considered <em>edit.</em>
</h2>
</div>
<a class="text-link" href="?page=shop">Shop all objects ↗</a>
</div>
<div class="product-grid">
<?php foreach($featured as $p)product_card($p);
    ?>
</div>
</section>
<section class="manifesto">
<div class="manifesto-image">
<img src="https://images.unsplash.com/photo-1616486338812-3dadae4b4ace?auto=format&fit=crop&w=1300&q=85" alt="A quiet, sunlit living space">
</div>
<div class="manifesto-copy">
<span class="eyebrow">LESS NOISE. MORE MEANING.</span>
<h2>Make room<br>for what <em>matters.</em>
</h2>
<p>We believe the things you keep should earn their place. We look for useful beauty, honest materials and makers who care about what they put into the world.</p>
<a class="button light" href="?page=about">A little about us <span>↗</span>
</a>
<span class="manifesto-mark">N / F</span>
</div>
</section>
<section class="section journal-preview">
<div class="section-heading">
<div>
<span class="eyebrow">NOTES FROM OUR WORLD</span>
<h2>The Sunday <em>journal.</em>
</h2>
</div>
<a class="text-link" href="?page=journal">All stories ↗</a>
</div>
<div class="journal-grid">
<?php foreach(array_slice(db()->query('SELECT * FROM articles ORDER BY id')->fetchAll(),0,2) as $i=>$a):?>
<a class="journal-card" href="?page=article&id=<?=$a['id']?>
">
<div class="journal-image">
<img src="https://images.unsplash.com/<?= $i?'photo-1494438639946-1ebd1d20bf85':'photo-1441986300917-64674bd600d8'?>
?auto=format&fit=crop&w=900&q=85" alt="">
<span class="journal-arrow">↗</span>
</div>
<div class="journal-meta">
<span>
<?=h($a['category'])?>
</span>
<span>
<?=$a['minutes']?>
 MIN READ</span>
</div>
<h3>
<?=h($a['title'])?>
</h3>
<p>
<?=h($a['excerpt'])?>
</p>
<span class="text-link">Read the story →</span>
</a>
<?php endforeach;
    ?>
</div>
</section>
<section class="closing-cta">
<span>✳ &nbsp;GOOD THINGS, WELL CHOSEN</span>
<h2>Find your new <em>favourite.</em>
</h2>
<a href="?page=shop" class="button dark">Shop the collection <span>↗</span>
</a>
</section>
</main>
<?php layout('Objects for the everyday',ob_get_clean());

}

function page_shop(): void {
    $q=trim((string)($_GET['q']??''));
    $cat=trim((string)($_GET['cat']??''));
    $items=products($q,$cat);
    $cats=db()->query('SELECT DISTINCT category FROM products ORDER BY category')->fetchAll(PDO::FETCH_COLUMN);
    ob_start();
    ?>
<main class="page-wrap">
<div class="shop-intro">
<span class="eyebrow">THE NORTH / FORM COLLECTION</span>
<h1>Objects for <em>living.</em>
</h1>
<p>Useful beauty, considered carefully. Pieces to bring a little more intention to the everyday.</p>
</div>
<div class="shop-tools">
<div class="filter-chips">
<a class="chip<?=$cat===''?'active':''?>
" href="?page=shop">All objects <span>
<?=count(products())?>
</span>
</a>
<?php foreach($cats as $c):?>
<a class="chip<?=$cat===$c?'active':''?>
" href="?page=shop&cat=
<?=urlencode($c)?>
">
<?=h($c)?>
</a>
<?php endforeach;
    ?>
</div>
<span class="result-count">
<?=count($items)?>
 thoughtfully chosen objects</span>
</div>
<?php if($q):?>
<p class="search-summary">Showing results for “
<?=h($q)?>
” <a href="?page=shop">Clear search ×</a>
</p>
<?php endif;
    ?>
<div class="product-grid shop-grid">
<?php foreach($items as $p)product_card($p);
    ?>
</div>
<?php if(!$items):?>
<div class="empty-state">
<h2>Nothing on this shelf just yet.</h2>
<p>Try a different search or browse the full collection.</p>
<a class="button dark" href="?page=shop">Browse all objects ↗</a>
</div>
<?php endif;
    ?>
</main>
<?php layout('The collection',ob_get_clean());

}

function page_product(): void {
    $s=db()->prepare('SELECT * FROM products WHERE id=?');
    $s->execute([(int)($_GET['id']??0)]);
    $p=$s->fetch();
    if(!$p) {
        http_response_code(404);
        page_not_found();
        return;

    }
    ob_start();
    ?>
<main class="page-wrap">
<div class="crumb">
<a href="?">Home</a> / <a href="?page=shop">Shop</a> /
<?=h($p['name'])?>
</div>
<section class="product-detail">
<div class="detail-image">
<img src="<?=h($p['image'])?>
" alt="
<?=h($p['name'])?>
">
</div>
<div class="detail-copy">
<span class="eyebrow">
<?=h(strtoupper($p['category']))?>
 · CONSIDERED CHOICE</span>
<h1>
<?=h($p['name'])?>
</h1>
<div class="detail-price">
<?=money((float)$p['price'])?>
</div>
<p>
<?=h($p['description'])?>
</p>
<div class="stock-note">
<i>
</i> In stock and ready to find a home</div>
<form method="post" action="?action=cart_add">
<input type="hidden" name="csrf" value="<?=csrf()?>
">
<input type="hidden" name="id" value="<?=$p['id']?>
">
<div class="add-row">
<label>QTY <input type="number" name="qty" min="1" max="10" value="1">
</label>
<button class="button dark">Add to bag <span>↗</span>
</button>
</div>
</form>
<div class="detail-perks">
<div>
<span>✳</span>
<p>
<b>Thoughtfully sourced</b>
<br>Chosen for material and longevity.</p>
</div>
<div>
<span>↗</span>
<p>
<b>Easy, considered shipping</b>
<br>Complimentary over $100.</p>
</div>
<div>
<span>↺</span>
<p>
<b>A little time to decide</b>
<br>Easy returns within 30 days.</p>
</div>
</div>
</div>
</section>
<section class="section related">
<div class="section-heading">
<div>
<span class="eyebrow">MORE GOOD THINGS</span>
<h2>Made to go <em>together.</em>
</h2>
</div>
<a href="?page=shop" class="text-link">Shop all ↗</a>
</div>
<div class="product-grid">
<?php foreach(array_slice(products(),0,4) as $r)product_card($r);
    ?>
</div>
</section>
</main>
<?php layout($p['name'],ob_get_clean());

}

function page_cart(): void {
    $cart=$_SESSION['cart']??[];
    $rows=[];
    $total=0;
    foreach($cart as $id=>$qty) {
        $s=db()->prepare('SELECT * FROM products WHERE id=?');
        $s->execute([$id]);
        if($p=$s->fetch()) {
            $p['qty']=$qty;
            $p['line']=$p['price']*$qty;
            $total+=$p['line'];
            $rows[]=$p;

        }

    }
    ob_start();
    ?>
<main class="page-wrap">
<div class="page-title">
<span class="eyebrow">YOUR CONSIDERED CHOICES</span>
<h1>The shopping <em>bag.</em>
</h1>
</div>
<?php if(!$rows):?>
<div class="empty-state">
<span class="empty-icon">✳</span>
<h2>A little room for something lovely.</h2>
<p>Your bag is taking a moment to find its first favourite.</p>
<a href="?page=shop" class="button dark">Explore the collection ↗</a>
</div>
<?php else:?>
<div class="cart-layout">
<div class="cart-items">
<?php foreach($rows as $p):?>
<div class="cart-item">
<img src="<?=h($p['image'])?>
" alt="">
<div class="cart-item-info">
<small>
<?=h(strtoupper($p['category']))?>
</small>
<h3>
<?=h($p['name'])?>
</h3>
<span>
<?=money((float)$p['price'])?>
</span>
<form method="post" action="?action=cart_update">
<input type="hidden" name="csrf" value="<?=csrf()?>
">
<input type="hidden" name="id" value="<?=$p['id']?>
">
<label>QTY <input type="number" min="0" max="10" name="qty" value="<?=$p['qty']?>
">
</label>
<button class="remove-link" name="remove" value="1">Remove</button>
</form>
</div>
<b>
<?=money((float)$p['line'])?>
</b>
</div>
<?php endforeach;
    ?>
</div>
<aside class="order-summary">
<span class="eyebrow">THE DETAILS</span>
<h2>Order summary</h2>
<div>
<span>Subtotal</span>
<b>
<?=money((float)$total)?>
</b>
</div>
<div>
<span>Shipping</span>
<span>
<?=$total>=100?'Complimentary':'Calculated at checkout'?>
</span>
</div>
<div class="summary-total">
<span>Total</span>
<b>
<?=money((float)$total)?>
</b>
</div>
<p>Shipping and any taxes are confirmed in the next step.</p>
<a class="button dark full" href="?page=checkout">Continue to checkout <span>↗</span>
</a>
<a class="continue-link" href="?page=shop">← Keep browsing</a>
</aside>
</div>
<?php endif;
    ?>
</main>
<?php layout('Your shopping bag',ob_get_clean());

}

function page_checkout(): void {
    if(!user()) {
        notice('Please sign in or create an account to finish your order.','error');
        redirect('?page=login&next=checkout');

    }
    if(empty($_SESSION['cart']))redirect('?page=cart');
    $total=0;
    foreach($_SESSION['cart'] as $id=>$q) {
        $s=db()->prepare('SELECT price FROM products WHERE id=?');
        $s->execute([$id]);
        $total+=(float)$s->fetchColumn()*$q;

    }
    ob_start();
    ?>
<main class="page-wrap narrow">
<div class="page-title">
<span class="eyebrow">JUST A FEW DETAILS</span>
<h1>Nearly <em>yours.</em>
</h1>
<p>Secure checkout · Your details stay private</p>
</div>
<form class="form-card checkout-form" method="post" action="?action=place_order">
<input type="hidden" name="csrf" value="<?=csrf()?>
">
<h2>Delivery details</h2>
<label>Full name<input name="name" required value="<?=h(user()['name'])?>
">
</label>
<label>Email address<input name="email" type="email" required value="<?=h(user()['email'])?>
">
</label>
<label>Address<input name="address" required placeholder="Street and number">
</label>
<div class="form-row">
<label>City<input name="city" required>
</label>
<label>Postal code<input name="postal" required>
</label>
</div>
<label>Payment method<select name="payment">
<option>Card · demo checkout</option>
<option>PayPal · demo checkout</option>
</select>
</label>
<p class="demo-note">This is a demo storefront. No real payment details are collected.</p>
<div class="checkout-total">
<span>Order total</span>
<b>
<?=money($total)?>
</b>
</div>
<button class="button dark full">Place demo order <span>↗</span>
</button>
</form>
</main>
<?php layout('Secure checkout',ob_get_clean());

}

function page_login(): void {
    $mode=(string)($_GET['page']??'login');
    ob_start();
    ?>
<main class="auth-wrap">
<div class="auth-card">
<a class="wordmark" href="?">NORTH <i>/</i> FORM<span class="mark-dot">
</span>
</a>
<?php if($mode==='register'):?>
<span class="eyebrow">MAKE YOURSELF AT HOME</span>
<h1>A place of <em>your own.</em>
</h1>
<p>Keep track of orders and join the conversation.</p>
<form method="post" action="?action=register">
<input type="hidden" name="csrf" value="<?=csrf()?>
">
<label>Your name<input name="name" autocomplete="name" required>
</label>
<label>Email address<input type="email" name="email" autocomplete="email" required>
</label>
<label>Password<input type="password" name="password" minlength="12" maxlength="64" autocomplete="new-password" required>
<small>12 to 64 characters.</small>
</label>
<button class="button dark full">Create account ↗</button>
</form>
<p class="auth-switch">Already with us? <a href="?page=login">Sign in</a>
</p>
<?php else:?>
<span class="eyebrow">WELCOME BACK</span>
<h1>A familiar <em>place.</em>
</h1>
<p>Sign in to find your orders, stories and saved details.</p>
<form method="post" action="?action=login">
<input type="hidden" name="csrf" value="<?=csrf()?>
">
<label>Email address<input type="email" name="email" autocomplete="email" required>
</label>
<label>Password<input type="password" name="password" autocomplete="current-password" required>
</label>
<div class="forgot-row">
<a href="?page=forgot">Forgot your password?</a>
</div>
<button class="button dark full">Sign in ↗</button>
</form>
<p class="auth-switch">New around here? <a href="?page=register">Create an account</a>
</p>
<?php endif;
    ?>
</div>
<div class="auth-aside">
<img src="https://images.unsplash.com/photo-1600210492486-724fe5c67fb0?auto=format&fit=crop&w=1200&q=85" alt="A quiet living room">
<span>Make room for what matters. ✳</span>
</div>
</main>
<?php layout($mode==='register'?'Create an account':'Sign in',ob_get_clean());

}

function page_forgot(): void {
    ob_start();
    ?>
<main class="auth-wrap forgot-wrap">
<div class="auth-card">
<a class="wordmark" href="?">NORTH <i>/</i> FORM<span class="mark-dot">
</span>
</a>
<span class="eyebrow">A SMALL RESET</span>
<h1>Back to your <em>account.</em>
</h1>
<p>Enter your email and we’ll prepare a password reset link.</p>
<form method="post" action="?action=forgot">
<input type="hidden" name="csrf" value="<?=csrf()?>
">
<label>Email address<input type="email" name="email" required>
</label>
<button class="button dark full">Send reset link ↗</button>
</form>
<?php if(!empty($_SESSION['demo_reset'])):?>
<div class="demo-reset">
<b>Demo reset link</b>
<br>
<a href="<?=h($_SESSION['demo_reset'])?>
">Open your password reset form →</a>
<small>Shown for local development; production should send this by email.</small>
</div>
<?php endif;
    ?>
<p class="auth-switch">
<a href="?page=login">← Back to sign in</a>
</p>
</div>
<div class="auth-aside">
<img src="https://images.unsplash.com/photo-1494438639946-1ebd1d20bf85?auto=format&fit=crop&w=1200&q=85" alt="A softly lit home">
<span>You can always find your way back. ✳</span>
</div>
</main>
<?php layout('Reset your password',ob_get_clean());

}

function page_reset(): void {
    $token=(string)($_GET['token']??'');
    $tokenHash=preg_match('/\A[a-f0-9]{64}\z/i',$token)?hash('sha256',$token):'';
    $s=db()->prepare('SELECT email FROM resets WHERE token=? AND expires>?');
    $s->execute([$tokenHash,time()]);
    $email=$s->fetchColumn();
    ob_start();
    ?>
<main class="page-wrap narrow">
<div class="form-card">
<span class="eyebrow">A FRESH START</span>
<h1>Choose a new <em>password.</em>
</h1>
<?php if($email):?>
<form method="post" action="?action=reset">
<input type="hidden" name="csrf" value="<?=csrf()?>
">
<input type="hidden" name="token" value="<?=h($token)?>
">
<label>New password<input type="password" name="password" minlength="12" maxlength="64" required>
<small>12 to 64 characters.</small>
</label>
<label>Confirm password<input type="password" name="confirm" minlength="12" maxlength="64" required>
</label>
<button class="button dark full">Update password ↗</button>
</form>
<?php else:?>
<p>This reset link is invalid or has expired.</p>
<a href="?page=forgot" class="button dark">Request another link ↗</a>
<?php endif;
    ?>
</div>
</main>
<?php layout('Choose a new password',ob_get_clean());

}

function page_account(): void {
    if(!user()) {
        page_login();
        return;

    }
     $u=user();
    $s=db()->prepare('SELECT * FROM orders WHERE user_id=? ORDER BY id DESC');
    $s->execute([$u['id']]);
    $orders=$s->fetchAll();
    ob_start();
    ?>
<main class="page-wrap">
<div class="account-head">
<div>
<span class="eyebrow">YOUR NORTH / FORM</span>
<h1>Hello, <em>
<?=h(explode(' ',$u['name'])[0])?>
.</em>
</h1>
<p>A place for your orders, details and thoughts.</p>
</div>
<div class="account-shortcuts">
<?php if(is_admin()):?>
<a class="button outline" href="?page=admin">Open studio desk ↗</a>
<?php endif;
    ?>
<form method="post" action="?action=logout">
<input type="hidden" name="csrf" value="<?=csrf()?>
">
<button class="text-link signout-button">Sign out ↗</button>
</form>
</div>
</div>
<div class="account-tabs">
<a class="selected" href="?page=account">Overview</a>
<a href="#orders">Orders</a>
<a href="#profile">Profile</a>
</div>
<section id="profile" class="account-panel">
<div>
<span class="eyebrow">YOUR DETAILS</span>
<h2>A little about you.</h2>
<form class="profile-form" action="?action=profile" method="post">
<input type="hidden" name="csrf" value="<?=csrf()?>
">
<label>Name<input name="name" value="<?=h($u['name'])?>
" required>
</label>
<label>Email<input value="<?=h($u['email'])?>
" disabled>
</label>
<label>Your note<textarea name="bio" rows="3">
<?=h($u['bio'])?>
</textarea>
</label>
<button class="button outline">Save profile</button>
</form>
</div>
<div class="profile-aside">
<div class="avatar">
<?=h(strtoupper(substr($u['name'],0,1)))?>
</div>
<h3>
<?=h($u['name'])?>
</h3>
<span>MEMBER SINCE
<?=strtoupper(date('M Y',strtotime($u['created_at'])))?>
</span>
<p>
<?=h($u['bio'])?>
</p>
</div>
</section>
<?php if(admin_setup_available()&&$u['role']!=='admin'):?>
<section class="admin-setup-card">
<span class="eyebrow">LOCAL ADMIN SETUP</span>
<p>This account matches the configured administrator email.</p>
<form method="post" action="?action=admin_setup">
<input type="hidden" name="csrf" value="<?=csrf()?>
">
<label>Setup key<input type="password" name="admin_setup_key" required>
</label>
<button class="button outline">Enable admin role</button>
</form>
</section>
<?php endif;
    ?>
<section id="orders" class="orders-section">
<span class="eyebrow">A HISTORY OF GOOD THINGS</span>
<h2>Your orders.</h2>
<?php if(!$orders):?>
<div class="order-empty">No orders yet. <a href="?page=shop">Find your first favourite →</a>
</div>
<?php else:foreach($orders as $o):?>
<div class="order-row">
<div>
<b>Order #
<?=str_pad((string)$o['id'],5,'0',STR_PAD_LEFT)?>
</b>
<small>
<?=date('F j, Y',strtotime($o['created_at']))?>
 ·
<?=h($o['status'])?>
</small>
</div>
<strong>
<?=money((float)$o['total'])?>
</strong>
<details>
<summary>View items and delivery</summary>
<pre>
<?=h($o['items'])?>
<?= $o['address'] ? "\n\nDelivery: ".h($o['address']) : "" ?>
</pre>
</details>
<?php if($o['status']==='Processing'):?>
<form method="post" action="?action=order_cancel">
<input type="hidden" name="csrf" value="<?=csrf()?>
">
<input type="hidden" name="id" value="<?=$o['id']?>
">
<button class="remove-button">Cancel order</button>
</form>
<?php endif;
    ?>
</div>
<?php endforeach;
    endif;
    ?>
</section>
</main>
<?php layout('Your account',ob_get_clean());

}

function page_journal(): void {
    $articles=db()->query('SELECT * FROM articles ORDER BY id DESC')->fetchAll();
    $photos=['photo-1441986300917-64674bd600d8','photo-1494438639946-1ebd1d20bf85','photo-1455390582262-044cdead277a'];
    ob_start();
    ?>
<main class="page-wrap">
<div class="journal-intro">
<span class="eyebrow">A SUNDAY KIND OF READING</span>
<h1>The journal, <em>occasionally.</em>
</h1>
<p>Notes on the objects we keep, the people who make them and the small rituals in between.</p>
</div>
<div class="journal-list">
<?php foreach($articles as $i=>$a):?>
<a class="journal-row" href="?page=article&id=<?=$a['id']?>
">
<div class="journal-row-image">
<img src="https://images.unsplash.com/<?=$photos[$i%count($photos)]?>
?auto=format&fit=crop&w=1000&q=85" alt="">
<span>0
<?=($i+1)?>
</span>
</div>
<div class="journal-row-copy">
<span class="eyebrow">
<?=h($a['category'])?>
 ·
<?=$a['minutes']?>
 MIN READ</span>
<h2>
<?=h($a['title'])?>
</h2>
<p>
<?=h($a['excerpt'])?>
</p>
<span class="text-link">Read this story ↗</span>
<small>WORDS BY
<?=h(strtoupper($a['author']))?>
</small>
</div>
<b class="journal-row-arrow">↗</b>
</a>
<?php endforeach;
    ?>
</div>
</main>
<?php layout('The Sunday journal',ob_get_clean());

}

function page_article(): void {
    $s=db()->prepare('SELECT * FROM articles WHERE id=?');
    $s->execute([(int)($_GET['id']??0)]);
    $a=$s->fetch();
    if(!$a) {
        http_response_code(404);
        page_not_found();
        return;

    }
    $c=db()->prepare('SELECT c.*,u.name FROM comments c JOIN users u ON u.id=c.user_id WHERE article_id=? ORDER BY c.id DESC');
    $c->execute([$a['id']]);
    $comments=$c->fetchAll();
    $photo=$a['id']===1?'photo-1441986300917-64674bd600d8':'photo-1494438639946-1ebd1d20bf85';
    ob_start();
    ?>
<main class="article-page">
<div class="article-cover">
<img class="article-cover-image" src="https://images.unsplash.com/<?=$photo?>?auto=format&amp;fit=crop&amp;w=1800&amp;q=90" alt="" aria-hidden="true">
<div>
<span class="eyebrow">
<?=h($a['category'])?>
 ·
<?=$a['minutes']?>
 MIN READ</span>
<h1>
<?=h($a['title'])?>
</h1>
<p>
<?=h($a['excerpt'])?>
</p>
<span>BY
<?=h(strtoupper($a['author']))?>
 &nbsp;·&nbsp;
<?=date('F j, Y',strtotime($a['created_at']))?>
</span>
</div>
</div>
<article class="article-body">
<a class="text-link" href="?page=journal">← Back to the journal</a>
<p class="article-lede">
<?=h($a['excerpt'])?>
</p>
<?php foreach(explode("\n",$a['body']) as $paragraph):?>
<p>
<?=h($paragraph)?>
</p>
<?php endforeach;
    ?>
<div class="article-end">✳ &nbsp;Good things, well chosen.</div>
<div class="article-comments">
<span class="eyebrow">A THOUGHTFUL CONVERSATION</span>
<h2>Notes from <em>readers.</em>
</h2>
<?php if(user()):?>
<form class="comment-form" method="post" action="?action=comment">
<input type="hidden" name="csrf" value="<?=csrf()?>
">
<input type="hidden" name="article_id" value="<?=$a['id']?>
">
<textarea name="body" rows="3" required maxlength="1000" placeholder="Leave a kind, considered thought…">
</textarea>
<button class="button dark">Leave a note ↗</button>
</form>
<?php else:?>
<p>
<a href="?page=login">Sign in</a> to join the conversation.</p>
<?php endif;
    ?>
<?php foreach($comments as $comment):?>
<div class="comment">
<div class="comment-avatar">
<?=h(strtoupper(substr($comment['name'],0,1)))?>
</div>
<div>
<b>
<?=h($comment['name'])?>
</b>
<small>
<?=date('M j, Y',strtotime($comment['created_at']))?>
</small>
<p>
<?=nl2br(h($comment['body']))?>
</p>
<?php if(user()&&(user()['id']===$comment['user_id']||is_admin())):?>
<form method="post" action="?action=comment_delete">
<input type="hidden" name="csrf" value="<?=csrf()?>
">
<input type="hidden" name="article_id" value="<?=$a['id']?>
">
<input type="hidden" name="id" value="<?=$comment['id']?>
">
<button class="remove-link">Remove note</button>
</form>
<?php endif;
    ?>
</div>
</div>
<?php endforeach;
    ?>
<?php if(!$comments):?>
<p class="no-comments">A little quiet here. You could be the first to leave a note.</p>
<?php endif;
    ?>
</div>
</article>
</main>
<?php layout($a['title'],ob_get_clean());

}

function page_about(): void {
    ob_start();
    ?>
<main class="page-wrap">
<section class="about-hero">
<span class="eyebrow">A NOTE ON HOW WE CHOOSE</span>
<h1>Good things,<br>
<em>with a reason.</em>
</h1>
<p>North / Form is a small, independent shop for people who believe the everyday deserves a little more care.</p>
</section>
<div class="about-image">
<img src="https://images.unsplash.com/photo-1600210492486-724fe5c67fb0?auto=format&fit=crop&w=1800&q=90" alt="Sunlit, quietly considered room">
<span>THOUGHTFULLY MADE. MEANINGFULLY KEPT.</span>
</div>
<section class="about-columns">
<div>
<span class="eyebrow">OUR POINT OF VIEW</span>
<h2>Fewer things.<br>
<em>Better stories.</em>
</h2>
</div>
<div>
<p>We think a home is made in the small things: the cup you reach for first, a light that stays on while you read, a well-made object you pass on instead of throwing away.</p>
<p>So we work with independent makers, seek out honest materials and choose for function as carefully as form. We ask where something comes from, who made it and how it might age.</p>
<p>Not everything needs a story. But the things you live with should feel like they belong.</p>
<a class="button dark" href="?page=shop">Find your everyday ↗</a>
</div>
</section>
<section class="values">
<div>
<span>01</span>
<h3>Choose with care.</h3>
<p>Materials, makers and usefulness all matter. We look for the whole picture.</p>
</div>
<div>
<span>02</span>
<h3>Keep it useful.</h3>
<p>Beauty earns its place when it also makes daily life feel better.</p>
</div>
<div>
<span>03</span>
<h3>Make it last.</h3>
<p>We favour thoughtful construction and pieces worth keeping around.</p>
</div>
</section>
</main>
<?php layout('Our point of view',ob_get_clean());

}

function page_api(): void {
    ob_start();
    ?>
<main class="page-wrap narrow api-page">
<span class="eyebrow">BUILT TO BE USED</span>
<h1>A little window<br>into <em>our collection.</em>
</h1>
<p>The public North / Form API gives developers a simple read-only way to work with our products and journal.</p>
<?php foreach(['/api/products','/api/products?q=lamp&category=Objects','/api/articles','/api/articles/1','/api/health'] as $path):?>
<div class="api-call">
<span>GET</span>
<code>
<?=h($path)?>
</code>
<button data-copy="<?=h($path)?>
">Copy</button>
</div>
<?php endforeach;
    ?>
<pre>{
  "data": [{ "id": 1, "name": "Arc desk lamp", "category": "Objects",
    "price": 128, "description": "A sculptural, dimmable lamp…" }],
  "count": 8
}</pre>
<p class="api-foot">Responses are JSON. No API key required for public catalog and journal data.</p>
</main>
<?php layout('Public API',ob_get_clean());

}

function page_not_found(): void {
    ob_start();
    ?>
<main class="empty-state page-wrap">
<span class="eyebrow">A LITTLE OFF THE PATH</span>
<h1>Nothing to see <em>here.</em>
</h1>
<p>This page may have wandered off.</p>
<a class="button dark" href="?">Back to the beginning ↗</a>
</main>
<?php layout('Page not found',ob_get_clean());

}

