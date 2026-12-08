/* code for the error box, as to show when things are done improperly */
import { useEffect } from "react";

export default function ErrorBox({ message, onClose }) {
    useEffect(() => {
        const t = setTimeout(onClose, 5000);
        return () => clearTimeout(t);
    }, [message]);

    return (
        <div className="error-box">
            <span>{message}</span>
            <button type="button" onClick={onClose} aria-label="Dismiss">×</button>
        </div>
    );
}