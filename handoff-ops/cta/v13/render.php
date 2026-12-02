<?php
// Minimal WP stubs: render the block exactly as plugin 1.3.0 prints it. argv: lang_fallback post_url page_url title
define('ABSPATH','/');
$GLOBALS['opts']=['fbc_settings'=>['lang'=>$argv[1]], 'fbc_variants'=>['list'=>[['lang'=>'ru','nr'=>1,'title'=>'💗 Дорогие читатели!','body'=>'Запасной текст призыва.']]]];
$GLOBALS['meta']=['fbc_fb_post'=>$argv[2],'fbc_fb_page'=>$argv[3]];
function add_filter(){} function add_action(){} function add_shortcode(){} function register_activation_hook(){} function plugin_basename($f){return 'fb-comment-cta/fb-comment-cta.php';}
function get_option($k,$d=false){return $GLOBALS['opts'][$k]??$d;} function wp_parse_args($a,$d){return array_merge($d,$a);}
function esc_attr($s){return htmlspecialchars($s,ENT_QUOTES);} function esc_html($s){return htmlspecialchars($s,ENT_QUOTES);} function esc_url($s){return $s;}
function wp_json_encode($d){return json_encode($d,JSON_UNESCAPED_UNICODE);} function get_permalink(){return 'https://test.example/story-'.$GLOBALS['argv'][1];} function home_url(){return 'https://test.example';}
function wp_parse_url($u,$c){return parse_url($u,$c);} function get_the_title(){return $GLOBALS['argv'][4];} function wp_strip_all_tags($s){return strip_tags($s);} function strip_shortcodes($s){return $s;}
function plugins_url($p,$f){return $p;} function number_format_i18n($n){return number_format($n,0,'',' ');} function get_queried_object_id(){return 1;}
function get_post_meta($id,$k,$s){return $GLOBALS['meta'][$k]??'';}
require '/home/user/georgian_30lang/fb-comment-cta/fb-comment-cta.php';
$c=new FB_Comment_CTA(); $m=new ReflectionMethod($c,'block'); $m->setAccessible(true);
$back='<div style="max-width:640px;margin:40px auto 0;padding:20px 22px;border:1px solid #e2e2e2;border-radius:16px;background:#fafafa;text-align:center;"><p style="margin:0 0 10px;font-size:15px;color:#666;">Пропустили начало?</p><a href="#" style="font-size:17px;font-weight:700;color:#e10d0d;text-decoration:none;">← Читать историю с первой части</a></div>';
echo '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><link rel="stylesheet" href="assets/fbcta.css"></head><body style="background:#fff;padding:16px;font-family:Georgia"><p>...конец истории.</p>'.$m->invoke($c,'<p>Текст истории.</p>').$back.'<script src="assets/fbcta.js"></script></body></html>';
