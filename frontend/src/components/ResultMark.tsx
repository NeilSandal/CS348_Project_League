// The solid W / L square shown in both tables. Screen readers hear "Win" or "Loss".
export default function ResultMark({ won }: { won: boolean }) {
    return (
        <span className={`result ${won ? "result-win" : "result-loss"}`}>
            <span aria-hidden="true">{won ? "W" : "L"}</span>
            <span className="sr-only">{won ? "Win" : "Loss"}</span>
        </span>
    )
}
