"use client"

import ReactMarkdown from "react-markdown"
import remarkGfm from "remark-gfm"


export function MarkdownMessage({content}:{content:string}){
    return (
        <div className="markdown-message space-y-2 text-sm [&_a]:underline [&_code]:rounded [&_code]:bg-background/60 [&_code]:px-1 [&_h1]:text-base [&_h1]:font-semibold [&_h2]:text-sm [&_h2]:font-semibold [&_li]:ml-4 [&_ol]:list-decimal [&_p]:whitespace-pre-wrap [&_pre]:overflow-x-auto [&_pre]:rounded-md [&_pre]:bg-background/60 [&_pre]:p-2 [&_strong]:font-semibold [&_table]:w-full [&_table]:text-left [&_td]:border [&_td]:border-border [&_td]:px-2 [&_td]:py-1 [&_th]:border [&_th]:border-border [&_th]:px-2 [&_th]:py-1 [&_ul]:list-disc">
           <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>
        </div>
    )
}