f='/home/user/georgian_30lang/fb-comment-cta/fb-comment-cta.php'; s=open(f,encoding='utf-8').read()
def rep(a,b,cnt=1):
    global s
    assert s.count(a)==cnt,(a[:80],s.count(a)); s=s.replace(a,b)
rep(" * Description: At the end of part 4 of a story shows an editorial request to comment on Facebook, with 3 ready-made comments unique to each visitor (generated centrally in n8n). Counts views and clicks per call-to-action variant.\n * Version: 1.2.0",
    " * Description: At the end of part 4 of a story shows an editorial request in the language of the article: with a Facebook post link — 3 ready-made comments to copy; with only a Facebook page link — a request to like the page. All texts (heading, appeal, buttons) come from the central API in the article's language.\n * Version: 1.3.0")
rep("const VERSION    = '1.2.0';","const VERSION    = '1.3.0';")
rep("""			'lang'       => isset( $in['lang'], self::langs()[ $in['lang'] ] ) ? $in['lang'] : 'ru',""",
    """			'lang'       => isset( $in['lang'] ) && ( 'off' === $in['lang'] || isset( self::langs()[ $in['lang'] ] ) ) ? $in['lang'] : 'ru',""")
rep("""					<tr><th>Язык блока</th><td><select name="<?php echo esc_attr( $n ); ?>[lang]">
						<?php foreach ( self::langs() as $code => $label ) : ?>
							<option value="<?php echo esc_attr( $code ); ?>" <?php selected( $s['lang'], $code ); ?>><?php echo esc_html( $label ); ?></option>
						<?php endforeach; ?>
					</select><p class="description">Язык надписей, призыва и готовых комментариев.</p></td></tr>""",
"""					<tr><th>Запасной язык</th><td><select name="<?php echo esc_attr( $n ); ?>[lang]">
						<?php foreach ( self::langs() as $code => $label ) : ?>
							<option value="<?php echo esc_attr( $code ); ?>" <?php selected( $s['lang'], $code ); ?>><?php echo esc_html( $label ); ?></option>
						<?php endforeach; ?>
						<option value="off" <?php selected( $s['lang'], 'off' ); ?>>— не показывать блок, если API недоступен —</option>
					</select><p class="description">Язык блока на каждой странице = язык статьи: заголовок, призыв, кнопки и комментарии приходят из API уже на нужном языке (на одном сайте может быть много языков). Эта настройка нужна только когда API не ответил.</p></td></tr>""")
rep("""			<p>Блок выводится только в статьях, где n8n записал ссылку на страницу или публикацию Facebook (поля fbc_fb_page / fbc_fb_post). Блок «Обращение от редакции» с 3 готовыми комментариями выводится в конце каждой ЧАСТИ 4, перед ссылкой «Читать историю с первой части». В любое другое место можно поставить шорткод <code>[fb_comment_cta]</code>.</p>""",
"""			<p>Блок выводится только в статьях, где n8n записал ссылку на страницу или публикацию Facebook (поля fbc_fb_page / fbc_fb_post), в конце каждой ЧАСТИ 4, перед ссылкой «Читать историю с первой части». Есть ссылка на публикацию — «Обращение от редакции» с 3 готовыми комментариями; есть только ссылка на страницу — просьба перейти на страницу и поставить лайк (без комментариев). Все тексты — на языке статьи. В любое другое место можно поставить шорткод <code>[fb_comment_cta]</code>.</p>""")
old_start=s.index("	private function block( $content, $move = false ) {")
old_end=s.index("	public function assets() {")
new_block=open('/home/user/ops/cta/v13/block.php.txt',encoding='utf-8').read()
s=s[:old_start]+new_block+s[old_end:]
page=open('/home/user/ops/cta/v13/page_php.txt',encoding='utf-8').read()
rep("""		return isset( $all[ $lang ] ) ? $all[ $lang ] : $all['ru'];
	}""","""		/* Page mode (only a Facebook page link): ask to like the page. */
		$page = array(
%s
		);
		$l = isset( $all[ $lang ] ) ? $lang : 'ru';
		return array_merge( $all[ $l ], $page[ $l ] );
	}""" % page)
open(f,'w',encoding='utf-8').write(s)
print('ok')
