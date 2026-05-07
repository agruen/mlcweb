module Jekyll
  class RedirectStub < Page
    def initialize(site, base, dir, name, target)
      @site = site
      @base = base
      @dir  = dir
      @name = name
      self.process(@name)
      @data = {
        "layout" => nil,
        "sitemap" => false,
        "title" => "Redirecting…"
      }
      @content = <<~HTML
        <!DOCTYPE html>
        <html lang="en"><head><meta charset="utf-8" />
        <title>Redirecting…</title>
        <meta http-equiv="refresh" content="0; url=#{target}" />
        <link rel="canonical" href="#{target}" />
        <meta name="robots" content="noindex" />
        </head><body><p>Redirecting to <a href="#{target}">#{target}</a>.</p>
        <script>window.location.replace(#{target.inspect});</script>
        </body></html>
      HTML
      @output = @content
    end

    def render(layouts, site_payload)
      @output = @content
    end

    def output
      @content
    end
  end

  class RedirectsGenerator < Generator
    safe true
    priority :low

    def generate(site)
      data = site.data["redirects"]
      return unless data
      data.each do |entry|
        from = entry["from"].to_s
        to = entry["to"].to_s
        next if from.empty? || to.empty?
        # Compute filename and dir from the from path
        path = from.sub(%r{^/}, "")
        path = path.sub(%r{/$}, "")
        if path.empty?
          dir, name = "", "index.html"
        else
          dir = path
          name = "index.html"
        end
        page = RedirectStub.new(site, site.source, "/#{dir}", name, to)
        page.data["permalink"] = from.end_with?("/") ? from : "#{from}/"
        site.pages << page
      end
    end
  end
end
