/******/ (function() { // webpackBootstrap
/******/ 	"use strict";
/******/ 	var __webpack_modules__ = ({

/***/ 15:
/***/ (function(module, __unused_webpack_exports, __webpack_require__) {



const $ = __webpack_require__(669);

class Accordion {

	constructor( options ) {
		this.defaults = {};
		this.settings = $.extend( true, {}, this.defaults, options );
		this.setup();
	}

	setup() {
		if( $('.accordion').length ) {
			this.events();
		} else {
			return;
		}
	}

	events() {
		var acc = $(".accordion__hd");
		var abd = $(".accordion__bd");
		abd.hide();

		acc.click(function(){
			var el = $(this);
			var par = el.parents('.accordion');
			var bd = par.find('.accordion__bd');
			if(par.hasClass('is-open')) {
				bd.slideUp();
				par.removeClass('is-open');
			} else {
				bd.slideDown();
				par.addClass('is-open');
			}
		});

	}
}

module.exports = Accordion;


/***/ }),

/***/ 770:
/***/ (function(module, __unused_webpack_exports, __webpack_require__) {



const $ = __webpack_require__(669);

class App {

	constructor( options ) {

		$(function(){
			setTimeout(function(){
				$('body').addClass('page-ready');
			}, 400);
		});

		if ( ! ('ontouchstart' in window) ) {
			document.documentElement.classList.add('no-touch');
		}

		if ( 'ontouchstart' in window ) {
			document.documentElement.classList.add('is-touch');
		}

		if (navigator.appVersion.indexOf("Win")!=-1) {
			document.documentElement.classList.add('is-windows');
		}

		if(window.location.hostname == 'localhost' || window.location.hostname == '127.0.0.1' || window.location.hostname == '192.168.50.86'){
			document.body.classList.add('localhost');
		}

		if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
			document.body.classList.add('darkmode');
		}

		var links = $('.btn, .link');
		links.each(function(){
			if( $(this).text().indexOf('newsletter') >= 0 ) {
				console.log('here');
				$(this).attr('data-modal', 'signup-modal');
			}
		});

		var modalOpen = $('*[data-modal]');

		$(document).on('click', '*[data-modal]', function(event){
			event.preventDefault();
      let trigger = $(this).attr('data-modal');
      let target = $("#" + trigger);
      if( target.hasClass('is-active') ) {
        target.removeClass('is-active');
        $('body').removeClass('modal-is-active');
      } else {
        target.addClass('is-active');
        $('body').addClass('modal-is-active');
      }
		});



		// equal height items
		$(window).load(function(){
			if( $('.row--images .rte').length ) {
				var maxHeight = 0;
				$('.row--images ').each(function(){
					var kids = $(this).find('.rte');
					kids.each(function(){
						if ($(this).height() > maxHeight) { maxHeight = $(this).height(); }
						$(this).css('min-height', maxHeight);
					});
				});
			}
		});


		var tableBlocks = $('.table-block');
		function setBlockHeights() {
			var maxHeight = 0;
			tableBlocks.each(function(){
				var kids = $(this).find('.table-block__inner');
				kids.each(function(){
					if ($(this).height() > maxHeight) { maxHeight = $(this).height(); }
					$(this).css('min-height', maxHeight);
				});
			});
			tableBlocks.each(function(){
				var kids = $(this).find('.table-block__inner');
				kids.each(function(){
					if ($(this).height() > maxHeight) { maxHeight = $(this).height(); }
					$(this).css('min-height', maxHeight);
				});
			});
		}

		var cards = $('.block-card');
		function setCardHeights() {
			var maxCardHeight = 0;
			if( cards.length > 1 ) {
				$('.wp-block-group').each(function(){
					var kids = $(this).find('.block-card');
					if(kids.length > 1) {
						kids.each(function(){
							if ($(this).height() > maxCardHeight) { maxCardHeight = $(this).height(); }
							$(this).css('min-height', maxCardHeight);
						});
					}
				});
				$('.wp-block-group').each(function(){
					var kids = $(this).find('.block-card');
					if(kids.length > 1) {
						kids.each(function(){
							if ($(this).height() > maxCardHeight) { maxCardHeight = $(this).height(); }
							$(this).css('min-height', maxCardHeight);
						});
					}
				});
			}
		}

		$(window).load(function(){
			if( tableBlocks.length ) {
				setBlockHeights();
			}
			if( cards.length ) {
				setCardHeights();
			}
			setTimeout(function(){
				setBlockHeights();
				setCardHeights();
			}, 2000);
		});

		$(window).resize(function(){
			if( tableBlocks.length ) {
				setBlockHeights();
			}
			if( cards.length ) {
				setCardHeights();
			}
		});
	}

}

module.exports = App;


/***/ }),

/***/ 96:
/***/ (function(module, __unused_webpack_exports, __webpack_require__) {



const $ = __webpack_require__(669);

class Header {

	constructor( options ) {

		var el = $('#site-header'),
			w = $(window),
			b = $('body'),
			d = document;

		var lastScrollTop = 0;
		var threshold = 100;

		d.addEventListener("scroll", function () {
			if (w.scrollTop() >= threshold) {
				b.addClass('is-sticky');
			} else {
				b.removeClass('is-sticky');
			}

			var st = window.pageYOffset || document.documentElement.scrollTop;
			if (st > lastScrollTop) {
				if (b.hasClass('scrolling-up')) {
					b.removeClass('scrolling-up')
				}
			} else {
				if (!b.hasClass('scrolling-up')) {
					b.addClass('scrolling-up');
				}
			}
			lastScrollTop = st <= 0 ? 0 : st;
		}, false);

		$(document).ready(function(){
			if ($(document).scrollTop() >= threshold) {
				b.addClass('is-sticky');
			}
		});


		$('.burger').click(function(){
			if ( $('body').hasClass('menu-is-open') ) {
				$('body').removeClass('menu-is-open')
			} else {
				$('body').addClass('menu-is-open')
			}
		});

		$('.site-search-trigger').click(function(){
			if ( $('body').hasClass('search-is-open') ) {
				$('body').removeClass('search-is-open');
			} else {
				$('body').addClass('search-is-open');
				$('.site-search-desktop #s').focus();
			}
		});
		$('.site-search-desktop__screen').click(function(){
			$('body').removeClass('search-is-open');
		});


		$('body').on('keyup', function (e) {
			switch (e.which) {
				case 27:
					$('body').removeClass('search-is-open');
					break;
			}
		});

		function setMenuHeight() {
			$('.desktop-navigation > ul > li.menu-item-has-children > .sub-menu').each(function() {
				var subMenuHeight = $(this).outerHeight(); // Get the height of the .sub-menu
				$(this).after('<div class="js-menu-panel"></div>');
				$(this).next('.js-menu-panel').css('min-height', subMenuHeight + 'px');
			});
		}


		$(document).ready(function() {
			setMenuHeight();
		});

		$(window).resize(function() {
			setMenuHeight();
		});


		$('.desktop-navigation > ul > li.menu-item-has-children').on('mouseenter', function(){
			$(this).addClass('is-hovering');
			if( !$(this).hasClass('js-mega-menu') ) {
				$(this).find('.js-menu-panel').addClass('is-open');
			}
		});
		$('.desktop-navigation > ul > li.menu-item-has-children').on('mouseout', function(){
			$(this).find('.js-menu-panel').removeClass('is-open');
			$('li.menu-item-has-children.is-hovering').removeClass('is-hovering');
		});

		$('.js-mega-menu > ul > li.menu-item-has-children > a').click(function(e){
			e.preventDefault();
		});

		$('.desktop-navigation > ul > li.menu-item-has-children').on('focus', function(){
			$('#blank-panel').removeClass('is-open');
			$('li.menu-item-has-children.is-hovering').removeClass('is-hovering');
		});


		$('.desktop-navigation > ul > li.menu-item-has-children').on('focusin', function() {
			$(this).addClass('is-focused');
		});

		$('.desktop-navigation > ul > li.menu-item-has-children').on('focusout', function() {
			$(this).removeClass('is-focused');
		});


		if( $('.js-person-slide-out') ) {
			$('.slide-out__screen, .slide-out__top-bar button').click(function(){
				$('.js-person-slide-out').removeClass('is-active');
				$('body').removeClass('slide-out-is-active');
			});

			$('*[data-open-details]').click(function() {
				var target = $(this).attr('data-open-details');
				$('#' + target + '.js-person-slide-out').addClass('is-active');
				$('body').addClass('slide-out-is-active');
			});
		}
	}

}

module.exports = Header;


/***/ }),

/***/ 297:
/***/ (function(module, __unused_webpack_exports, __webpack_require__) {



const $ = __webpack_require__(669);

class ScrollTo {


	constructor( options ) {
		//setup any defaults
		this.defaults = {};
		//merge options with defaults
		this.settings = $.extend( true, {}, this.defaults, options );
		this.setup();
	}

	setup() {

		if( $('*[data-scroll-to]').length ) {
			this.events();
		} else {
			return;
		}

	}

	events() {

		$('*[data-scroll-to]').on('click touchstart:not(touchmove)', function(e) {
			e.preventDefault();
			var trigger = $(this).attr('data-scroll-to'),
			target = $("#" + trigger),
			ss = 1000, //scroll speed
			o = 0; // offset

			if( $(this).attr('data-scroll-speed') ) {
				ss = $(this).attr('data-scroll-speed');
			}

			if( $(this).attr('data-scroll-offset') ) {
				o = $(this).attr('data-scroll-offset');
			}

			$('html, body').animate({
				scrollTop: target.offset().top - o
			}, ss);

			if ($(window).width() < 782) {
				if ($('.sub-nav').length) {
					$('.sub-nav').removeClass('is-open');
					$('.sub-nav-list').slideUp(400);
				}
			}
		});
	}
}

module.exports = ScrollTo;


/***/ }),

/***/ 654:
/***/ (function(module, __unused_webpack_exports, __webpack_require__) {



const $ = __webpack_require__(669);
//const tween = require('../gsap.min.js');

class ViewportGut {

  constructor( options ) {
    this.events();
  }

  events() {

    let options = {
      root: null,
      rootMargin: "-20px",
      //threshold: .1
    };

    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        const square = entry.target;

        if (entry.isIntersecting) {
          square.classList.add("in-view");

          if( square.getAttribute('data-count') ) {
            var item = square;
            let el = jQuery(square);
            let count = el.attr('data-count');
            let fin = el.text();
            // let finWidth = el.width() + 10;
            // el.css('width', finWidth);
            let counter = { var: 0 };

            el.html('0');

            setTimeout(function(){
              gsap.to(counter, 2, {
                val: count,
                roundProps:"val",
                onUpdate:function(){
                  var num = Math.ceil(counter.val);
                  el.html(num);
                },
                onComplete: function() {
                  el.html(fin);
                },
                ease:Circ.easeOut
              });
            }, 300);
          }

          return;
        }
      });
    }, options);

    var elements = document.querySelectorAll('.wp-block-image, .wp-block-column, .wp-block-group > .wp-block-heading, .wp-block-group > p, .wp-block-group > ul, .wp-block-group > .wp-block-buttons, .wp-block-media-text');

    for (let element of elements) {
      observer.observe(element);
    }

  }

}

module.exports = ViewportGut;


/***/ }),

/***/ 435:
/***/ (function(module, __unused_webpack_exports, __webpack_require__) {



const $ = __webpack_require__(669);
//const tween = require('../gsap.min.js');

class Viewport {

	constructor( options ) {
		this.events();
	}

	events() {

		let options = {
			root: null,
			rootMargin: "-20px",
			//threshold: .1
		};

		const observer = new IntersectionObserver((entries) => {
			entries.forEach((entry) => {
				const square = entry.target;

				if (entry.isIntersecting) {
					square.classList.add("in-view");

					if( square.getAttribute('data-count') ) {
							var item = square;
							let el = jQuery(square);
							let count = el.attr('data-count');
							let fin = el.text();
							// let finWidth = el.width() + 10;
							// el.css('width', finWidth);
							let counter = { var: 0 };

							el.html('0');

							setTimeout(function(){
								gsap.to(counter, 2, {
									val: count,
									roundProps:"val",
									onUpdate:function(){
										var num = Math.ceil(counter.val);
										el.html(num);
									},
									onComplete: function() {
										el.html(fin);
									},
									ease:Circ.easeOut
								});
							}, 300);
						}

					return;
				}
			});
		}, options);

		var elements = document.querySelectorAll('*[data-animate], *[data-animate-in], *[data-detect-viewport]');

		for (let element of elements) {
			observer.observe(element);
		}

	}

}

module.exports = Viewport;


/***/ }),

/***/ 669:
/***/ (function(module) {

module.exports = jQuery;

/***/ })

/******/ 	});
/************************************************************************/
/******/ 	// The module cache
/******/ 	var __webpack_module_cache__ = {};
/******/ 	
/******/ 	// The require function
/******/ 	function __webpack_require__(moduleId) {
/******/ 		// Check if module is in cache
/******/ 		var cachedModule = __webpack_module_cache__[moduleId];
/******/ 		if (cachedModule !== undefined) {
/******/ 			return cachedModule.exports;
/******/ 		}
/******/ 		// Create a new module (and put it into the cache)
/******/ 		var module = __webpack_module_cache__[moduleId] = {
/******/ 			// no module.id needed
/******/ 			// no module.loaded needed
/******/ 			exports: {}
/******/ 		};
/******/ 	
/******/ 		// Execute the module function
/******/ 		__webpack_modules__[moduleId](module, module.exports, __webpack_require__);
/******/ 	
/******/ 		// Return the exports of the module
/******/ 		return module.exports;
/******/ 	}
/******/ 	
/************************************************************************/


const $ = __webpack_require__(669);
const App = __webpack_require__(770);
const Viewport = __webpack_require__(435);
const ViewportGut = __webpack_require__(654);
const Header = __webpack_require__(96);
//const Animations = require('./modules/animations.js');
const ScrollTo = __webpack_require__(297);
const Accordion = __webpack_require__(15);
//const Draw = require('./modules/draw.js');
//const Click = require('./modules/click.js');
//const Filters = require('./modules/filters.js');
//const SplitText = require('./modules/splitText.js');

$(function(){
	let app = new App();
	let viewport = new Viewport();
	let viewportGut = new ViewportGut();
	let header = new Header();
	//let animations = new Animations();
	let scrollTo = new ScrollTo();
	let accordion = new Accordion();
	//let draw = new Draw();
	//let click = new Click();
});

/******/ })()
;