import asyncio
from crawl4ai import AsyncWebCrawler
from crawl4ai.async_configs import BrowserConfig, CrawlerRunConfig
from crawl4ai.content_filter_strategy import PruningContentFilter
from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator
from crawl4ai import CacheMode

OUTPUT_FILE = "markdown.md"

async def crawl_urls(urls: list[str]):
    browser_conf = BrowserConfig(
        headless=True,
        verbose=False,
    )

    run_conf = CrawlerRunConfig(
        cache_mode=CacheMode.BYPASS,
        markdown_generator=DefaultMarkdownGenerator(
            content_filter=PruningContentFilter()
        ),
        screenshot=False
    )

    async with AsyncWebCrawler(config=browser_conf) as crawler:
        results = await crawler.arun_many(
            urls=urls,
            config=run_conf
        )
        return results

async def main():
    urls = [
        "https://www.cazelabs.com/",
        "https://www.cazelabs.com/about-us/",
        "https://www.cazelabs.com/bizconai-2/",
        "https://www.cazelabs.com/cargocontainerai-2/",
        "https://www.cazelabs.com/caze-cost-sense-2/",
        "https://www.cazelabs.com/caze-data-sense-2/",
        "https://www.cazelabs.com/caze-security-sense-2/",
        "https://www.cazelabs.com/codesecai-2/",
        "https://www.cazelabs.com/docsense-2/",
        "https://www.cazelabs.com/hire-sense-2/",
        "https://www.cazelabs.com/metproai-2/",
        "https://www.cazelabs.com/redteamai-2/",
        "https://www.cazelabs.com/web-sense-2/",
        "https://www.cazelabs.com/news/",
        "https://www.cazelabs.com/caze-hire-sense-documentation/",
        "https://www.cazelabs.com/caze-metproai-feedback/",
        "https://www.cazelabs.com/contact-us/",
        "https://www.cazelabs.com/enterprise-confirmation/",
        "https://www.cazelabs.com/feedback-confirmation/",
        "https://www.cazelabs.com/hiresense-enterprise-enquiry/",
        "https://www.cazelabs.com/hiresense-trial-apply/",
        "https://www.cazelabs.com/hiresense-trial-feedback/",
        "https://www.cazelabs.com/privacy-policy/",
        "https://www.cazelabs.com/request-demo/",
        "https://www.cazelabs.com/terms-of-use/"
    ]

    results = await crawl_urls(urls)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for res in results:
            f.write(f"# {res.url}\n\n")
            if res.success:
                f.write(res.markdown.raw_markdown)
            else:
                f.write(f"❌ Failed to crawl: {res.exception}\n")
            f.write("\n\n---\n\n")

    print(f"✅ Crawl complete. Markdown saved to {OUTPUT_FILE}")

if __name__ == "__main__":
    asyncio.run(main())
