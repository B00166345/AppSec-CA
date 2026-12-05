<?php
declare(strict_types=1);

const APP_NAME = 'NORTH / FORM';

const DB_FILE = __DIR__ . '/../storage/northform.sqlite';
const LOGIN_WINDOW_SECONDS = 900;
const LOGIN_LOCK_SECONDS = 900;
const ADMIN_REAUTH_SECONDS = 600;

if (session_status() !== PHP_SESSION_ACTIVE) {
    session_set_cookie_params([
        'httponly' => true,
        'secure' => !empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off',
        'samesite' => 'Lax',
        'path' => '/',
    ]);
    session_start();
}

function db(): PDO {
     static $pdo;
     if (!$pdo) {
         $pdo = new PDO('sqlite:' . DB_FILE, null, null, [PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION, PDO::ATTR_DEFAULT_FETCH_MODE=>PDO::FETCH_ASSOC]);
         $pdo->exec('PRAGMA foreign_keys=ON');
         schema($pdo);

    }
     return $pdo;

}

function schema(PDO $p): void {

$p->exec("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,email TEXT UNIQUE NOT NULL,password TEXT NOT NULL,role TEXT NOT NULL DEFAULT 'customer',bio TEXT DEFAULT 'Thoughtful things, chosen well.',auth_version INTEGER NOT NULL DEFAULT 1,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)");

$p->exec('CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,category TEXT NOT NULL,price REAL NOT NULL,description TEXT NOT NULL,image TEXT NOT NULL,stock INTEGER NOT NULL DEFAULT 20,featured INTEGER NOT NULL DEFAULT 0)');

$p->exec('CREATE TABLE IF NOT EXISTS articles(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT NOT NULL,category TEXT NOT NULL,excerpt TEXT NOT NULL,body TEXT NOT NULL,author TEXT NOT NULL,minutes INTEGER NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)');

$p->exec('CREATE TABLE IF NOT EXISTS comments(id INTEGER PRIMARY KEY AUTOINCREMENT,article_id INTEGER NOT NULL REFERENCES articles(id),user_id INTEGER NOT NULL REFERENCES users(id),body TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)');

$p->exec("CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL REFERENCES users(id),items TEXT NOT NULL,total REAL NOT NULL,status TEXT NOT NULL DEFAULT 'Processing',address TEXT DEFAULT '',created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)");

$p->exec('CREATE TABLE IF NOT EXISTS resets(email TEXT PRIMARY KEY,token TEXT NOT NULL,expires INTEGER NOT NULL)');
$p->exec('CREATE TABLE IF NOT EXISTS login_attempts(id INTEGER PRIMARY KEY AUTOINCREMENT,email TEXT NOT NULL,ip TEXT NOT NULL,attempted_at INTEGER NOT NULL,success INTEGER NOT NULL,reason TEXT NOT NULL,counts_toward_lock INTEGER NOT NULL DEFAULT 0)');
$p->exec('CREATE TABLE IF NOT EXISTS login_locks(email TEXT PRIMARY KEY,locked_until INTEGER NOT NULL)');
$p->exec('CREATE TABLE IF NOT EXISTS security_events(id INTEGER PRIMARY KEY AUTOINCREMENT,event_type TEXT NOT NULL,user_id INTEGER,ip TEXT NOT NULL,detail TEXT NOT NULL,created_at INTEGER NOT NULL)');
$p->exec('CREATE TABLE IF NOT EXISTS app_settings(setting_key TEXT PRIMARY KEY,setting_value TEXT NOT NULL)');

$cols=array_column($p->query('PRAGMA table_info(users)')->fetchAll(), 'name');
if(!in_array('auth_version',$cols,true)) $p->exec('ALTER TABLE users ADD COLUMN auth_version INTEGER NOT NULL DEFAULT 1');

if(!$p->query("SELECT 1 FROM app_settings WHERE setting_key='dummy_password_hash'")->fetchColumn()) {
    $dummy=$p->prepare("INSERT INTO app_settings(setting_key,setting_value) VALUES('dummy_password_hash',?)");
    $dummy->execute([password_hash_value(bin2hex(random_bytes(32)))]);
}

if(!$p->query("SELECT 1 FROM app_settings WHERE setting_key='reset_token_hash_migration'")->fetchColumn()) {
    // Discard legacy plaintext reset tokens once; all newly issued tokens are SHA-256 digests.
    $p->exec('DELETE FROM resets');
    $p->exec("INSERT INTO app_settings(setting_key,setting_value) VALUES('reset_token_hash_migration','complete')");
}

$cols=array_column($p->query('PRAGMA table_info(users)')->fetchAll(), 'name');
     if(!in_array('role',$cols,true)) $p->exec("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'customer'");

$cols=array_column($p->query('PRAGMA table_info(orders)')->fetchAll(), 'name');
     if(!in_array('address',$cols,true)) $p->exec("ALTER TABLE orders ADD COLUMN address TEXT DEFAULT ''");

if ((int)$p->query('SELECT COUNT(*) FROM products')->fetchColumn()===0) {

$items=[['Arc desk lamp','Objects',128,'A sculptural, dimmable lamp with a quiet presence.','photo-1507473885765-e6ed057f782c',1],['Daybreak ceramic set','Objects',64,'Hand-finished stoneware for the first cup of the day.','photo-1490312278390-ab64016e0aa9',1],['Field notes, set of 3','Paper',22,'Three lay-flat notebooks, made for ideas in motion.','photo-1455390582262-044cdead277a',0],['Everyday tote','Carry',48,'A generous everyday carryall in dense organic cotton.','photo-1590874103328-eac38a683ce7',0],['Stillwater glass carafe','Objects',76,'Mouth-blown glass with a considered, easy pour.','photo-1514228742587-6b1558fcca3d',1],['Soft structure throw','Living',112,'A softly woven layer for slow Sunday afternoons.','photo-1600210492486-724fe5c67fb0',0],['Studio headphones','Sound',189,'Warm, detailed sound made for long listening.','photo-1505740420928-5e560c06d30e',0],['Small ritual candle','Living',36,'Cedar, fig leaf and a little space to breathe.','photo-1603006905003-be475563bc59',0]];

$q=$p->prepare('INSERT INTO products(name,category,price,description,image,featured) VALUES(?,?,?,?,?,?)');
         foreach($items as $x)$q->execute([$x[0],$x[1],$x[2],$x[3],'https://images.unsplash.com/'.$x[4].'?auto=format&fit=crop&w=1000&q=85',$x[5]]);

    }

if ((int)$p->query('SELECT COUNT(*) FROM articles')->fetchColumn()===0) {
         $a=[['The art of buying fewer, better things','POINT OF VIEW','A gentler way to think about the objects we bring into our homes.','Good design is often quiet. It earns its place over time, works with what you already own, and asks very little of you. We started North / Form with a simple question: what if shopping felt more considered? Each object here is chosen for its material, its maker and the small daily rituals it improves. Buying well is not about having more. It is about having a relationship with the things you keep.','Mara Ellison',5],['A slower morning, by design','RITUALS','Five small details that make a weekday morning feel like yours.','Leave the phone in another room. Put water on before you need it. Let light enter the room. Keep one beautiful cup close at hand. A ritual does not need to be elaborate to be restorative; it just needs to belong to you. These are the small choices that give a day its own shape.','Noah Park',4],['Inside the hands of a maker','STUDIO VISIT','On patience, imperfection, and the pleasure of making something useful.','We visited a small ceramics studio on the coast last month. The shelves were lined with test glazes and half-finished vessels. Our host talked about the useful tension between precision and surprise: make the form with care, then allow the material to leave its mark. We came home thinking about what it means to make something for everyday life.','Iris Cole',7]];
         $q=$p->prepare('INSERT INTO articles(title,category,excerpt,body,author,minutes) VALUES(?,?,?,?,?,?)');
         foreach($a as $x)$q->execute($x);

    }

}

function h(?string $s): string {
    return htmlspecialchars($s??'',ENT_QUOTES|ENT_SUBSTITUTE,'UTF-8');

}

function money(float $v): string {
    return '$'.number_format($v,2);

}

function user(): ?array {
    if(empty($_SESSION['uid']))return null;
    $q=db()->prepare('SELECT id,name,email,bio,role,auth_version,created_at FROM users WHERE id=?');
    $q->execute([$_SESSION['uid']]);
    $u=$q->fetch();
    if(!$u||(int)($_SESSION['auth_version']??0)!==(int)$u['auth_version']) {
        unset($_SESSION['uid'],$_SESSION['auth_version'],$_SESSION['admin_reauth_at']);
        rotate_csrf();
        session_regenerate_id(true);
        notice('Your session has ended. Please sign in again.','error');
        return null;
    }
    return $u;

}

function is_admin(): bool {
     $u=user();
     return $u && $u['role']==='admin';

}

function require_login(): array {
     $u=user();
     if(!$u) {
        http_response_code(401);
        exit('Sign in required.');

    }
     return $u;

}

function require_admin(): array {
     $u=require_login();
     if($u['role']!=='admin') {
        log_security_event('admin_access_denied',(int)$u['id'],'Account lacks the admin role.');
        http_response_code(403);
        exit('Administrator access required.');

    }
     return $u;

}

function csrf(): string {
    if(empty($_SESSION['csrf']))$_SESSION['csrf']=bin2hex(random_bytes(24));
    return $_SESSION['csrf'];

}

function rotate_csrf(): void {
    $_SESSION['csrf']=bin2hex(random_bytes(24));
}

function verify_csrf(): void {
    if(!hash_equals(csrf(),(string)($_POST['csrf']??''))) {
        http_response_code(419);
        exit('Session expired. Please go back and try again.');

    }

}

function password_algorithm(): string|int {
    return defined('PASSWORD_ARGON2ID') ? PASSWORD_ARGON2ID : PASSWORD_BCRYPT;
}

function password_hash_value(string $password): string {
    $algorithm=password_algorithm();
    $hash=password_hash($password,$algorithm,password_hash_options());
    if($hash===false) throw new RuntimeException('Password hashing is unavailable.');
    return $hash;
}

function password_hash_options(): array {
    return password_algorithm()===PASSWORD_BCRYPT?['cost'=>12]:[];
}

function password_character_count(string $password): int {
    $matched=preg_match_all('/./us',$password,$characters);
    return $matched===false?-1:$matched;
}

function password_is_valid(string $password): bool {
    if(str_contains($password,"\0")) return false;
    $length=password_character_count($password);
    if($length<12||$length>64) return false;
    // bcrypt processes at most 72 bytes; reject longer UTF-8 input if Argon2id is unavailable.
    return password_algorithm()!==PASSWORD_BCRYPT||strlen($password)<=72;
}

function verify_password(string $password,string $hash): bool {
    if(str_contains($password,"\0")) return false;
    return password_verify($password,$hash);
}

function dummy_password_hash(): string {
    $s=db()->prepare("SELECT setting_value FROM app_settings WHERE setting_key='dummy_password_hash'");
    $s->execute();
    return (string)$s->fetchColumn();
}

function client_ip(): string {
    return substr((string)($_SERVER['REMOTE_ADDR']??'unknown'),0,64);
}

function log_security_event(string $type,?int $userId,string $detail): void {
    $s=db()->prepare('INSERT INTO security_events(event_type,user_id,ip,detail,created_at) VALUES(?,?,?,?,?)');
    $s->execute([$type,$userId,client_ip(),$detail,time()]);
}

function log_login_attempt(string $email,bool $success,string $reason,bool $countsTowardLock): void {
    $s=db()->prepare('INSERT INTO login_attempts(email,ip,attempted_at,success,reason,counts_toward_lock) VALUES(?,?,?,?,?,?)');
    $s->execute([$email,client_ip(),time(),$success?1:0,$reason,$countsTowardLock?1:0]);
}

function admin_reauth_required(): bool {
    return empty($_SESSION['admin_reauth_at'])||time()-(int)$_SESSION['admin_reauth_at']>=ADMIN_REAUTH_SECONDS;
}

function admin_reauth_field(): void {
    if(!admin_reauth_required()) return;
    ?>
<label>Confirm admin password<input type="password" name="admin_password" autocomplete="current-password" required><small>Required after 10 minutes.</small></label>
<?php
}

function require_admin_reauth(): array {
    $u=require_admin();
    if(!admin_reauth_required()) return $u;
    $s=db()->prepare('SELECT password FROM users WHERE id=?');
    $s->execute([$u['id']]);
    $hash=(string)$s->fetchColumn();
    $entered=$_POST['admin_password']??'';
    if(!is_string($entered)||!verify_password($entered,$hash)) {
        log_security_event('admin_reauth_failed',(int)$u['id'],'Password confirmation was missing or incorrect.');
        http_response_code(403);
        exit('Admin password confirmation is required. Return to the admin desk, refresh the page, and try again.');
    }
    $_SESSION['admin_reauth_at']=time();
    return $u;
}

function admin_setup_available(): bool {
    if(!getenv('ADMIN_EMAIL')||strlen((string)getenv('ADMIN_SETUP_KEY'))<24) return false;
    return (int)db()->query("SELECT COUNT(*) FROM users WHERE role='admin'")->fetchColumn()===0;
}

function parse_quantity(mixed $value,int $minimum,int $maximum): ?int {
    if(!is_string($value)||!preg_match('/\A[0-9]+\z/',$value)||strlen($value)>3) return null;
    $quantity=(int)$value;
    return $quantity>=$minimum&&$quantity<=$maximum?$quantity:null;
}

function redirect(string $url): never {
    header('Location: '.$url);
    exit;

}

function notice(string $text,string $type='ok'): void {
    $_SESSION['flash']=['text'=>$text,'type'=>$type];

}

function flash(): ?array {
    $f=$_SESSION['flash']??null;
    unset($_SESSION['flash']);
    return $f;

}

function products(string $q='',string $cat=''): array {
    $sql='SELECT * FROM products WHERE 1';
    $a=[];
    if($q!=='') {
        $sql.=' AND (name LIKE ? OR description LIKE ? OR category LIKE ?)';
        $a=['%'.$q.'%','%'.$q.'%','%'.$q.'%'];

    }
    if($cat!=='') {
        $sql.=' AND category=?';
        $a[]=$cat;

    }
     $sql.=' ORDER BY featured DESC,id';
    $s=db()->prepare($sql);
    $s->execute($a);
    return $s->fetchAll();

}

function layout(string $title,string $content): void {
    $u=user();
    $f=flash();
    ?>
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#f6f5f0">
<title>
<?=h($title)?>
 —
<?=APP_NAME?>
</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:ital,wght@0,500;0,600;1,500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="public/style.css">
</head>
<body>
<div class="announcement">A little more considered. Complimentary shipping over $100 <span>↗</span>
</div>
<header class="topbar">
<a class="wordmark" href="?">NORTH <i>/</i> FORM<span class="mark-dot">
</span>
</a>
<nav>
<a href="?page=shop">Shop</a>
<a href="?page=journal">Journal</a>
<a href="?page=about">Our point of view</a>
<?php if(is_admin()):?>
<a href="?page=admin">Studio desk</a>
<?php endif;
    ?>
</nav>
<div class="top-actions">
<form class="nav-search" action="">
<input type="hidden" name="page" value="shop">
<input name="q" placeholder="Search the collection" aria-label="Search">
<button aria-label="Submit search">⌕</button>
</form>
<a class="icon-link" href="?page=account" aria-label="Account">♙</a>
<a class="bag-link" href="?page=cart">Bag <span>
<?=array_sum($_SESSION['cart']??[])?>
</span>
</a>
</div>
</header>
<?php if($f):?>
<div class="toast<?=h($f['type'])?>
">
<?=h($f['text'])?>
</div>
<?php endif;
    ?>
<?=$content?>
<footer>
<div class="footer-main">
<div>
<a class="wordmark" href="?">NORTH <i>/</i> FORM<span class="mark-dot">
</span>
</a>
<p>Objects for the everyday.<br>Chosen with intention.</p>
</div>
<div>
<b>Explore</b>
<a href="?page=shop">The collection</a>
<a href="?page=journal">Journal</a>
<a href="?page=about">Our point of view</a>
</div>
<div>
<b>Help & account</b>
<a href="?page=account">Your account</a>
<a href="?page=api">Public API</a>
<a href="mailto:hello@northandform.example">Get in touch</a>
</div>
<div class="newsletter">
<b>Occasional notes, thoughtfully sent.</b>
<form method="post" action="?action=subscribe">
<input type="hidden" name="csrf" value="<?=csrf()?>
">
<input type="email" name="email" required placeholder="Your email address">
<button>Sign me up ↗</button>
</form>
<small>By subscribing, you agree to our very reasonable emails.</small>
</div>
</div>
<div class="footer-bottom">
<span>©
<?=date('Y')?>
 North / Form. Made to be lived with.</span>
<span>Designed for the long run&nbsp;&nbsp; ✳</span>
</div>
</footer>
<script src="public/app.js">
</script>
</body>
</html>
<?php
}

function product_card(array $p): void {
    ?>
<a class="product-card" href="?page=product&id=<?=$p['id']?>
">
<div class="product-image">
<img loading="lazy" src="<?=h($p['image'])?>
" alt="
<?=h($p['name'])?>
">
<button class="quick-view" aria-label="View<?=h($p['name'])?>
">↗</button>
<?php if($p['featured']):?>
<span class="tag">CONSIDERED CHOICE</span>
<?php endif;
    ?>
</div>
<div class="product-meta">
<div>
<small>
<?=h(strtoupper($p['category']))?>
</small>
<h3>
<?=h($p['name'])?>
</h3>
</div>
<b>
<?=money((float)$p['price'])?>
</b>
</div>
</a>
<?php
}


if(($_SERVER['REQUEST_METHOD']??'GET')==='POST') verify_csrf();

require __DIR__ . '/pages.php';

require __DIR__ . '/admin.php';

require __DIR__ . '/actions.php';
