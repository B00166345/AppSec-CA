<?php
function page_admin(): void {

require_admin();

$products=db()->query('SELECT * FROM products ORDER BY id DESC')->fetchAll();

$articles=db()->query('SELECT * FROM articles ORDER BY id DESC')->fetchAll();

$comments=db()->query('SELECT c.*,u.name,a.title FROM comments c JOIN users u ON u.id=c.user_id JOIN articles a ON a.id=c.article_id ORDER BY c.id DESC')->fetchAll();

ob_start();
    ?>
<main class="page-wrap admin-page">
<div class="account-head">
<div>
<span class="eyebrow">NORTH / FORM MANAGEMENT</span>
<h1>Studio <em>desk.</em>
</h1>
<p>Manage catalog, stories and reader notes.</p>
</div>
<span class="role-pill">ADMINISTRATOR</span>
</div>
<div class="admin-grid">
<section class="admin-panel">
<span class="eyebrow">CATALOG ·
<?=count($products)?>
 ITEMS</span>
<h2>Add a product</h2>
<form method="post" action="?action=product_save">
<input type="hidden" name="csrf" value="<?=csrf()?>
">
<?php admin_reauth_field();?>
<label>Name<input name="name" required maxlength="120">
</label>
<div class="form-row">
<label>Category<input name="category" required>
</label>
<label>Price<input name="price" type="number" min="0.01" step="0.01" required>
</label>
</div>
<label>Description<textarea name="description" rows="3" required>
</textarea>
</label>
<label>Image URL<input name="image" type="url" required>
</label>
<div class="form-row">
<label>Stock<input name="stock" type="number" min="0" value="20">
</label>
<label>Featured<select name="featured">
<option value="0">No</option>
<option value="1">Yes</option>
</select>
</label>
</div>
<button class="button dark">Create product ↗</button>
</form>
</section>
<section class="admin-panel">
<span class="eyebrow">JOURNAL ·
<?=count($articles)?>
 STORIES</span>
<h2>Write an article</h2>
<form method="post" action="?action=article_save">
<input type="hidden" name="csrf" value="<?=csrf()?>
">
<?php admin_reauth_field();?>
<label>Title<input name="title" required maxlength="180">
</label>
<div class="form-row">
<label>Category<input name="category" required>
</label>
<label>Author<input name="author" required>
</label>
</div>
<label>Excerpt<textarea name="excerpt" rows="2" required>
</textarea>
</label>
<label>Article body<textarea name="body" rows="5" required>
</textarea>
</label>
<label>Reading time, minutes<input name="minutes" type="number" min="1" max="90" value="5">
</label>
<button class="button dark">Publish article ↗</button>
</form>
</section>
</div>
<section class="admin-list">
<div class="section-heading">
<div>
<span class="eyebrow">EDIT OR REMOVE</span>
<h2>Products.</h2>
</div>
</div>
<?php foreach($products as $p):?>
<form class="admin-row" method="post" action="?action=product_save">
<input type="hidden" name="csrf" value="<?=csrf()?>
">
<?php admin_reauth_field();?>
<input type="hidden" name="id" value="<?=$p['id']?>
">
<label>Name<input name="name" value="<?=h($p['name'])?>
" required>
</label>
<label>Category<input name="category" value="<?=h($p['category'])?>
" required>
</label>
<label>Price<input name="price" type="number" step=".01" min=".01" value="<?=$p['price']?>
" required>
</label>
<label>Stock<input name="stock" type="number" min="0" value="<?=$p['stock']?>
">
</label>
<label>Image URL<input name="image" value="<?=h($p['image'])?>
" required>
</label>
<label>Description<input name="description" value="<?=h($p['description'])?>
" required>
</label>
<label>Featured<select name="featured">
<option value="0"<?=$p['featured']?'':'selected'?>
>No</option>
<option value="1"<?=$p['featured']?'selected':''?>
>Yes</option>
</select>
</label>
<button class="button outline">Save changes</button>
<button class="remove-button" type="submit" formaction="?action=product_delete" formmethod="post" onclick="return confirm('Delete this product?')">Delete</button>
</form>
<?php endforeach;
    ?>
</section>
<section class="admin-list">
<div class="section-heading">
<div>
<span class="eyebrow">EDIT OR REMOVE</span>
<h2>Journal stories.</h2>
</div>
</div>
<?php foreach($articles as $a):?>
<form class="admin-row article-admin-row" method="post" action="?action=article_save">
<input type="hidden" name="csrf" value="<?=csrf()?>
">
<?php admin_reauth_field();?>
<input type="hidden" name="id" value="<?=$a['id']?>
">
<label>Title<input name="title" value="<?=h($a['title'])?>
" required>
</label>
<label>Category<input name="category" value="<?=h($a['category'])?>
" required>
</label>
<label>Author<input name="author" value="<?=h($a['author'])?>
" required>
</label>
<label>Excerpt<input name="excerpt" value="<?=h($a['excerpt'])?>
" required>
</label>
<label>Body<textarea name="body" rows="4" required>
<?=h($a['body'])?>
</textarea>
</label>
<label>Minutes<input name="minutes" type="number" min="1" max="90" value="<?=$a['minutes']?>
">
</label>
<button class="button outline">Save changes</button>
<button class="remove-button" type="submit" formaction="?action=article_delete" formmethod="post" onclick="return confirm('Delete this article and its comments?')">Delete</button>
</form>
<?php endforeach;
    ?>
</section>
<section class="admin-list">
<div class="section-heading">
<div>
<span class="eyebrow">COMMUNITY MODERATION</span>
<h2>Reader notes.</h2>
</div>
</div>
<?php if(!$comments):?>
<p class="empty-admin">No comments to moderate.</p>
<?php endif;
    foreach($comments as $c):?>
<div class="moderation-row">
<div>
<b>
<?=h($c['name'])?>
</b>
<small>on
<?=h($c['title'])?>
 ·
<?=date('M j, Y',strtotime($c['created_at']))?>
</small>
<p>
<?=nl2br(h($c['body']))?>
</p>
</div>
<form method="post" action="?action=comment_delete">
<input type="hidden" name="csrf" value="<?=csrf()?>
">
<?php admin_reauth_field();?>
<input type="hidden" name="id" value="<?=$c['id']?>
">
<button class="remove-button">Remove note</button>
</form>
</div>
<?php endforeach;
    ?>
</section>
</main>
<?php layout('Studio desk',ob_get_clean());

}

